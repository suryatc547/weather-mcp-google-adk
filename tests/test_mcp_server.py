"""Integration tests for the Weather Intelligence FastMCP server via in-memory Client."""

import httpx
import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from weather_mcp_server.server import mcp
from weather_mcp_server.services.geocoding import clear_geocoding_cache


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    clear_geocoding_cache()


def _install_mock_http(monkeypatch: pytest.MonkeyPatch, handler) -> None:
    real_async_client = httpx.AsyncClient

    def patched_async_client(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr("weather_mcp_server.services.http_client.httpx.AsyncClient", patched_async_client)


@pytest.mark.asyncio
async def test_mcp_server_discovers_all_four_tools() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()

    names = {tool.name for tool in tools}
    assert names == {
        "search_location",
        "get_current_weather",
        "get_weather_forecast",
        "get_hourly_forecast",
    }

    schemas = {tool.name: tool.input_schema for tool in tools}
    assert schemas["get_weather_forecast"]["properties"]["days"]["maximum"] == 7
    assert schemas["get_weather_forecast"]["properties"]["days"]["minimum"] == 1
    assert schemas["get_hourly_forecast"]["properties"]["hours"]["maximum"] == 168


@pytest.mark.asyncio
async def test_mcp_tools_end_to_end_happy_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "geocoding-api" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "name": "Bengaluru",
                            "country": "India",
                            "country_code": "IN",
                            "admin1": "Karnataka",
                            "latitude": 12.9716,
                            "longitude": 77.5946,
                            "timezone": "Asia/Kolkata",
                        }
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "timezone": "Asia/Kolkata",
                "current": {
                    "time": "2026-11-28T14:00",
                    "temperature_2m": 28.5,
                    "relative_humidity_2m": 65,
                    "apparent_temperature": 30.2,
                    "precipitation": 0.0,
                    "weather_code": 2,
                    "wind_speed_10m": 12.4,
                },
                "daily": {
                    "time": ["2026-11-29", "2026-11-30"],
                    "weather_code": [61, 0],
                    "temperature_2m_max": [30.0, 31.0],
                    "temperature_2m_min": [22.0, 21.5],
                    "precipitation_probability_max": [50, 10],
                },
                "hourly": {
                    "time": ["2026-11-28T14:00", "2026-11-28T15:00"],
                    "temperature_2m": [28.5, 29.0],
                    "precipitation_probability": [10, 15],
                    "weather_code": [2, 1],
                },
            },
        )

    _install_mock_http(monkeypatch, handler)

    async with Client(mcp) as client:
        loc_res = await client.call_tool("search_location", {"city": "Bengaluru", "country": "India"})
        assert loc_res.data["matches"][0]["name"] == "Bengaluru"

        cur_res = await client.call_tool("get_current_weather", {"city": "Bengaluru"})
        assert cur_res.data["temperature"] == 28.5
        assert cur_res.data["precipitation"] == 0.0
        assert cur_res.data["weather_condition"] == "Partly cloudy"

        daily_res = await client.call_tool("get_weather_forecast", {"city": "Bengaluru", "days": 2})
        assert len(daily_res.data["forecast"]) == 2
        assert daily_res.data["forecast"][0]["weather_condition"] == "Slight rain"

        hourly_res = await client.call_tool("get_hourly_forecast", {"city": "Bengaluru", "hours": 2})
        assert len(hourly_res.data["hourly_forecast"]) == 2


@pytest.mark.asyncio
async def test_mcp_tools_surface_ambiguity_and_not_found_cleanly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        city = request.url.params.get("name", "")
        if city == "Springfield":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "name": "Springfield",
                            "country": "United States",
                            "admin1": "Illinois",
                            "latitude": 39.8,
                            "longitude": -89.6,
                            "timezone": "America/Chicago",
                        },
                        {
                            "name": "Springfield",
                            "country": "United States",
                            "admin1": "Missouri",
                            "latitude": 37.2,
                            "longitude": -93.3,
                            "timezone": "America/Chicago",
                        },
                    ]
                },
            )
        return httpx.Response(200, json={"results": []})

    _install_mock_http(monkeypatch, handler)

    async with Client(mcp) as client:
        empty_search = await client.call_tool("search_location", {"city": "UnknownCity"})
        assert empty_search.data["matches"] == []
        assert "No matching locations" in empty_search.data["message"]

        with pytest.raises(ToolError, match="Multiple locations matched 'Springfield'"):
            await client.call_tool("get_current_weather", {"city": "Springfield"})

        with pytest.raises(ToolError, match="No matching location found"):
            await client.call_tool("get_current_weather", {"city": "UnknownCity"})


@pytest.mark.asyncio
async def test_mcp_tools_reject_out_of_bounds_duration() -> None:
    async with Client(mcp) as client:
        with pytest.raises(Exception):
            await client.call_tool("get_weather_forecast", {"city": "Chennai", "days": 10})
