"""Current weather MCP tool backed by Open-Meteo."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from weather_mcp_server.services.weather_api import fetch_current_weather
from weather_mcp_server.tools._common import READ_ONLY_TOOL_ANNOTATIONS, run_service_call


def register_current_weather_tools(mcp: FastMCP) -> None:
    """Register current weather tools on the FastMCP server."""

    @mcp.tool(
        name="get_current_weather",
        description=(
            "Get current weather conditions (temperature, feels-like, humidity, "
            "wind speed, precipitation, and weather condition) for a city."
        ),
        annotations=READ_ONLY_TOOL_ANNOTATIONS,
    )
    async def get_current_weather(
        city: Annotated[
            str,
            Field(
                min_length=1,
                description="City name to retrieve current weather for (e.g., 'Bengaluru').",
            ),
        ],
        country: Annotated[
            str | None,
            Field(
                default=None,
                description="Optional country name or ISO code to disambiguate cities (e.g., 'India').",
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Retrieve normalized current weather conditions for a city."""
        return await run_service_call(fetch_current_weather(city=city, country=country))
