"""Unit tests for the current weather service."""

import httpx
import pytest

from weather_mcp_server.services.errors import UpstreamServiceError
from weather_mcp_server.services.weather_api import fetch_current_weather


@pytest.mark.asyncio
async def test_fetch_current_weather_preserves_zero_and_timezone() -> None:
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
        assert request.url.params["timezone"] == "auto"
        return httpx.Response(
            200,
            json={
                "timezone": "Asia/Kolkata",
                "current_units": {
                    "temperature_2m": "°C",
                    "apparent_temperature": "°C",
                    "relative_humidity_2m": "%",
                    "wind_speed_10m": "km/h",
                    "precipitation": "mm",
                },
                "current": {
                    "time": "2026-11-28T14:00",
                    "temperature_2m": 0.0,
                    "relative_humidity_2m": 65,
                    "apparent_temperature": 0.0,
                    "precipitation": 0.0,
                    "weather_code": 0,
                    "wind_speed_10m": 0.0,
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        data = await fetch_current_weather("Bengaluru", country="India", client=client)

    assert data["location"] == "Bengaluru"
    assert data["country"] == "India"
    assert data["temperature"] == 0.0
    assert data["feels_like"] == 0.0
    assert data["precipitation"] == 0.0
    assert data["wind_speed"] == 0.0
    assert data["weather_condition"] == "Clear sky"
    assert data["timezone"] == "Asia/Kolkata"
    assert data["observed_at"] == "2026-11-28T14:00"
    assert data["units"]["temperature"] == "°C"


@pytest.mark.asyncio
async def test_fetch_current_weather_distinguishes_missing_fields() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "geocoding-api" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "name": "Delhi",
                            "country": "India",
                            "latitude": 28.65,
                            "longitude": 77.23,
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
                    "temperature_2m": 24.0,
                    "relative_humidity_2m": None,
                    "weather_code": 2,
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        data = await fetch_current_weather("Delhi", client=client)

    assert data["temperature"] == 24.0
    assert data["humidity"] is None
    assert data["precipitation"] is None
    assert data["weather_condition"] == "Partly cloudy"


@pytest.mark.asyncio
async def test_fetch_current_weather_rejects_missing_current_block() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "geocoding-api" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "name": "Delhi",
                            "country": "India",
                            "latitude": 28.65,
                            "longitude": 77.23,
                            "timezone": "Asia/Kolkata",
                        }
                    ]
                },
            )
        return httpx.Response(200, json={"timezone": "Asia/Kolkata"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(UpstreamServiceError, match="missing current"):
            await fetch_current_weather("Delhi", client=client)
