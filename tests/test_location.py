"""Unit tests for Open-Meteo geocoding and WMO weather code utilities."""

import httpx
import pytest

from weather_mcp_server.services.errors import (
    AmbiguousLocationError,
    InvalidInputError,
    LocationNotFoundError,
    UpstreamServiceError,
)
from weather_mcp_server.services.geocoding import resolve_single_location, search_locations
from weather_mcp_server.utils.weather_codes import describe_weather_code


def _mock_client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.mark.asyncio
async def test_search_locations_normalizes_matches() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["name"] == "Bengaluru"
        assert request.url.params["language"] == "en"
        assert request.url.params["format"] == "json"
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

    async with _mock_client(handler) as client:
        matches = await search_locations("Bengaluru", country="India", client=client)

    assert matches == [
        {
            "name": "Bengaluru",
            "country": "India",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "timezone": "Asia/Kolkata",
            "admin1": "Karnataka",
            "country_code": "IN",
        }
    ]


@pytest.mark.asyncio
async def test_search_locations_returns_empty_for_unknown_city() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"generationtime_ms": 0.4})

    async with _mock_client(handler) as client:
        matches = await search_locations("NoSuchCityAnywhere", client=client)

    assert matches == []


@pytest.mark.asyncio
async def test_resolve_single_location_raises_on_ambiguous_matches() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "name": "Hyderabad",
                        "country": "India",
                        "country_code": "IN",
                        "admin1": "Telangana",
                        "latitude": 17.385,
                        "longitude": 78.4867,
                        "timezone": "Asia/Kolkata",
                    },
                    {
                        "name": "Hyderabad",
                        "country": "Pakistan",
                        "country_code": "PK",
                        "admin1": "Sindh",
                        "latitude": 25.396,
                        "longitude": 68.3578,
                        "timezone": "Asia/Karachi",
                    },
                ]
            },
        )

    async with _mock_client(handler) as client:
        with pytest.raises(AmbiguousLocationError) as exc_info:
            await resolve_single_location("Hyderabad", client=client)
        assert len(exc_info.value.matches) == 2

        resolved = await resolve_single_location("Hyderabad", country="India", client=client)
        assert resolved["country"] == "India"
        assert resolved["timezone"] == "Asia/Kolkata"


@pytest.mark.asyncio
async def test_resolve_single_location_raises_not_found() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"results": []})

    async with _mock_client(handler) as client:
        with pytest.raises(LocationNotFoundError):
            await resolve_single_location("Atlantis", client=client)


@pytest.mark.asyncio
async def test_search_locations_validates_empty_city() -> None:
    with pytest.raises(InvalidInputError):
        await search_locations("   ")


@pytest.mark.asyncio
async def test_search_locations_handles_timeout_and_malformed_json() -> None:
    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    async with _mock_client(timeout_handler) as client:
        with pytest.raises(UpstreamServiceError, match="timed out"):
            await search_locations("Bengaluru", client=client)

    def bad_json_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-json")

    async with _mock_client(bad_json_handler) as client:
        with pytest.raises(UpstreamServiceError, match="unreadable"):
            await search_locations("Bengaluru", client=client)


def test_describe_weather_code_distinguishes_zero_and_none() -> None:
    assert describe_weather_code(0) == "Clear sky"
    assert describe_weather_code(2) == "Partly cloudy"
    assert describe_weather_code(None) == "Unknown"
    assert describe_weather_code(999) == "Unknown weather code (999)"
