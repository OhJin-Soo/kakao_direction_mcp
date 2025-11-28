# my_mcp/tools/directions.py
import os
from typing import Any, Dict, List, Optional
import httpx
from .. import mcp

KAKAO_DIR_URL = "https://apis-navi.kakaomobility.com/v1/waypoints/directions"
KAKAO_KEY = os.environ.get("KAKAO_REST_API_KEY")

def _normalize_coord(v: Any) -> str:
    return str(v).strip()

def _build_payload(
    origin: Dict[str, Any],
    destination: Dict[str, Any],
    waypoints: Optional[List[Dict[str, Any]]] = None,
    priority: str = "RECOMMEND",
    alternatives: bool = False,
    summary: bool = True,
) -> Dict[str, Any]:
    payload = {
        "origin": {"x": _normalize_coord(origin["x"]), "y": _normalize_coord(origin["y"])},
        "destination": {"x": _normalize_coord(destination["x"]), "y": _normalize_coord(destination["y"])},
        "priority": priority,
        "alternatives": bool(alternatives),
        "summary": bool(summary),
    }
    if waypoints:
        wp_list = []
        for wp in waypoints:
            wp_list.append({"name": wp.get("name", ""), "x": _normalize_coord(wp["x"]), "y": _normalize_coord(wp["y"])})
        payload["waypoints"] = wp_list
    return payload

@mcp.tool()
async def get_directions(
    origin: Dict[str, Any],
    destination: Dict[str, Any],
    waypoints: Optional[List[Dict[str, Any]]] = None,
    priority: str = "RECOMMEND",
    alternatives: bool = False,
    summary: bool = True,
) -> Dict[str, Any]:
    """
    Call Kakao Mobility Directions API and return structured result:
    { "summary": "...", "raw": {...} } or {"error": ...}
    """
    if not KAKAO_KEY:
        return {"error": "KAKAO_REST_API_KEY not set"}

    # minimal validation
    try:
        _ = origin["x"], origin["y"], destination["x"], destination["y"]
    except Exception:
        return {"error": "origin and destination must include 'x' and 'y'"}

    payload = _build_payload(origin, destination, waypoints, priority, alternatives, summary)
    headers = {"Content-Type": "application/json", "Authorization": f"KakaoAK {KAKAO_KEY}"}

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            r = await client.post(KAKAO_DIR_URL, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
        except httpx.HTTPStatusError as e:
            return {"error": "HTTP error", "status": e.response.status_code, "detail": e.response.text}
        except Exception as e:
            return {"error": "request failed", "detail": str(e)}

    # Try to build human-friendly summary (best-effort)
    summary_text = ""
    try:
        # Kakao response format may vary; try common keys
        # Look for 'routes' or 'summary' fields
        if isinstance(data, dict):
            # If "routes" present and has 'summary'
            if "routes" in data and data["routes"]:
                r0 = data["routes"][0]
                s = r0.get("summary") or r0.get("route", {}).get("summary", {})
                if s:
                    time_s = s.get("totalTime") or s.get("duration") or s.get("time")
                    dist_m = s.get("totalDistance") or s.get("distance")
                    if time_s is not None or dist_m is not None:
                        # convert
                        time_min = None
                        try:
                            time_min = round(float(time_s) / 60, 1)
                        except Exception:
                            pass
                        dist_km = None
                        try:
                            dist_km = round(float(dist_m) / 1000, 2)
                        except Exception:
                            pass
                        parts = []
                        if time_min is not None:
                            parts.append(f"Estimated time: {time_min} min")
                        if dist_km is not None:
                            parts.append(f"distance: {dist_km} km")
                        summary_text = ", ".join(parts)
            # fallback: top-level summary
            if not summary_text and "summary" in data:
                s = data["summary"]
                # adapt as above...
                time_s = s.get("duration") or s.get("time")
                dist_m = s.get("distance")
                # same conversion
                if time_s or dist_m:
                    try:
                        time_min = round(float(time_s) / 60, 1)
                    except Exception:
                        time_min = None
                    try:
                        dist_km = round(float(dist_m) / 1000, 2)
                    except Exception:
                        dist_km = None
                    parts = []
                    if time_min:
                        parts.append(f"Estimated time: {time_min} min")
                    if dist_km:
                        parts.append(f"distance: {dist_km} km")
                    summary_text = ", ".join(parts)
    except Exception:
        summary_text = ""

    if not summary_text:
        summary_text = "No quick summary available; see raw result."

    return {"summary": summary_text, "raw": data}
