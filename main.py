# main.py
# entrypoint: import all tools so decorators run and register tools to mcp
import my_mcp.tools.geocode  # registers geocode_place
import my_mcp.tools.directions  # registers get_directions

from my_mcp import mcp

if __name__ == "__main__":
    # choose transport as needed: stdio / sse / streamable-http
    mcp.run(transport="streamable-http")
