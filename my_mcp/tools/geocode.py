# my_mcp/tools/geocode.py
import os
from typing import Dict, Any, Optional
import httpx
from .. import mcp

KAKAO_LOCAL_URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
KAKAO_KEY = os.environ.get("KAKAO_REST_API_KEY")  # set this in environment

@mcp.tool()
async def geocode_place(query: str) -> Dict[str, Any]:
    """
    Query (place name/address) -> returns best-match place dict:
    { "name": place_name, "x": "lon", "y": "lat", "raw": {...} }
    If not found, returns {"error": "..."}
    """
    if not KAKAO_KEY:
        return {"error": "KAKAO_REST_API_KEY not set"}

    params = {"query": query, "size": 5}
    headers = {"Authorization": f"KakaoAK {KAKAO_KEY}"}

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.get(KAKAO_LOCAL_URL, params=params, headers=headers)
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            return {"error": "geocode request failed", "detail": str(e)}

    docs = data.get("documents", [])
    if not docs:
        return {"error": "no results", "query": query}

    first = docs[0]
    return {
        "name": first.get("place_name"),
        "x": first.get("x"),
        "y": first.get("y"),
        "raw": first,
        "candidates": [{"name": d.get("place_name"), "x": d.get("x"), "y": d.get("y")} for d in docs],
    }
