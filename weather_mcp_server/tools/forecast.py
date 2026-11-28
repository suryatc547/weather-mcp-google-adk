"""Daily and hourly weather forecast MCP tools backed by Open-Meteo."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from weather_mcp_server.services.weather_api import (
    MAX_FORECAST_DAYS,
    MAX_FORECAST_HOURS,
    fetch_daily_forecast,
    fetch_hourly_forecast,
)
from weather_mcp_server.tools._common import READ_ONLY_TOOL_ANNOTATIONS, run_service_call


def register_forecast_tools(mcp: FastMCP) -> None:
    """Register daily and hourly forecast tools on the FastMCP server."""

    @mcp.tool(
        name="get_weather_forecast",
        description=(
            "Get a multi-day daily weather forecast (1 to 7 days) including "
            "max/min temperatures, precipitation probability, and weather condition."
        ),
        annotations=READ_ONLY_TOOL_ANNOTATIONS,
    )
    async def get_weather_forecast(
        city: Annotated[
            str,
            Field(
                min_length=1,
                description="City name to retrieve the daily forecast for (e.g., 'Chennai').",
            ),
        ],
        days: Annotated[
            int,
            Field(
                default=5,
                ge=1,
                le=MAX_FORECAST_DAYS,
                description=f"Number of forecast days to return (1 to {MAX_FORECAST_DAYS}).",
            ),
        ] = 5,
        country: Annotated[
            str | None,
            Field(
                default=None,
                description="Optional country name or ISO code to disambiguate cities (e.g., 'India').",
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Retrieve a normalized daily weather forecast for a city."""
        return await run_service_call(
            fetch_daily_forecast(city=city, days=days, country=country)
        )

    @mcp.tool(
        name="get_hourly_forecast",
        description=(
            "Get an hourly weather forecast (1 to 168 hours) including hourly "
            "temperature, precipitation probability, and weather condition."
        ),
        annotations=READ_ONLY_TOOL_ANNOTATIONS,
    )
    async def get_hourly_forecast(
        city: Annotated[
            str,
            Field(
                min_length=1,
                description="City name to retrieve the hourly forecast for (e.g., 'Mumbai').",
            ),
        ],
        hours: Annotated[
            int,
            Field(
                default=12,
                ge=1,
                le=MAX_FORECAST_HOURS,
                description=f"Number of forecast hours to return (1 to {MAX_FORECAST_HOURS}).",
            ),
        ] = 12,
        country: Annotated[
            str | None,
            Field(
                default=None,
                description="Optional country name or ISO code to disambiguate cities (e.g., 'India').",
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Retrieve a normalized hourly weather forecast for a city."""
        return await run_service_call(
            fetch_hourly_forecast(city=city, hours=hours, country=country)
        )
