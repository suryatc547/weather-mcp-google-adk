"""FastMCP Weather Intelligence server initialization and entrypoint."""

import os

from dotenv import load_dotenv
from fastmcp import FastMCP

from weather_mcp_server.tools.current_weather import register_current_weather_tools
from weather_mcp_server.tools.forecast import register_forecast_tools
from weather_mcp_server.tools.location import register_location_tools

load_dotenv()


def create_server() -> FastMCP:
    """Create and configure the Weather Intelligence FastMCP server."""
    server = FastMCP(
        name="weather-intelligence",
        instructions=(
            "Provides real-time weather, multi-day forecasts, hourly forecasts, "
            "and city geocoding backed by Open-Meteo. Surface ambiguous location "
            "errors to the user instead of guessing."
        ),
        mask_error_details=True,
    )
    register_location_tools(server)
    register_current_weather_tools(server)
    register_forecast_tools(server)
    return server


mcp = create_server()


def main() -> None:
    """Run the Weather Intelligence MCP server over Streamable HTTP."""
    host = os.getenv("MCP_HOST", "0.0.0.0")
    port = int(os.getenv("PORT", os.getenv("MCP_PORT", "8080")))
    path = os.getenv("MCP_PATH", "/mcp")
    mcp.run(transport="streamable-http", host=host, port=port, path=path)


if __name__ == "__main__":
    main()
