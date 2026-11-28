"""Location search MCP tool backed by Open-Meteo Geocoding."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from weather_mcp_server.services.geocoding import search_locations
from weather_mcp_server.tools._common import READ_ONLY_TOOL_ANNOTATIONS, run_service_call


def register_location_tools(mcp: FastMCP) -> None:
    """Register location discovery tools on the FastMCP server."""

    @mcp.tool(
        name="search_location",
        description=(
            "Search for matching cities and resolve coordinates and timezones "
            "using Open-Meteo geocoding. Use this to disambiguate city names or "
            "find coordinates before querying weather."
        ),
        annotations=READ_ONLY_TOOL_ANNOTATIONS,
    )
    async def search_location(
        city: Annotated[
            str,
            Field(
                min_length=1,
                description="City name to search for (e.g., 'Bengaluru', 'London').",
            ),
        ],
        country: Annotated[
            str | None,
            Field(
                default=None,
                description="Optional country name or ISO code to narrow matches (e.g., 'India', 'IN').",
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Find matching locations and their coordinates/timezones for a city name."""
        matches = await run_service_call(search_locations(city=city, country=country))
        if not matches:
            return {
                "matches": [],
                "message": f"No matching locations found for '{city.strip()}'.",
            }
        return {"matches": matches}
