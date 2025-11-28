# my_mcp/__init__.py
from mcp.server.fastmcp import FastMCP

# create one shared FastMCP instance (json_response=True 권장)
mcp = FastMCP("my_mcp_maps", json_response=True)
