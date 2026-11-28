"""Unit tests for daily and hourly weather forecast services."""

import httpx
import pytest

from weather_mcp_server.services.errors import InvalidInputError
from weather_mcp_server.services.weather_api import (
    fetch_daily_forecast,
    fetch_hourly_forecast,
)


def _geo_result(name: str) -> dict:
    return {
        "results": [
            {
                "name": name,
                "country": "India",
                "latitude": 13.08,
                "longitude": 80.27,
                "timezone": "Asia/Kolkata",
            }
        ]
    }


@pytest.mark.asyncio
async def test_fetch_daily_forecast_returns_normalized_days() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "geocoding-api" in str(request.url):
            return httpx.Response(200, json=_geo_result("Chennai"))
        assert request.url.params["forecast_days"] == "2"
        assert request.url.params["timezone"] == "auto"
        return httpx.Response(
            200,
            json={
                "timezone": "Asia/Kolkata",
                "daily_units": {
                    "temperature_2m_max": "°C",
                    "temperature_2m_min": "°C",
                    "precipitation_probability_max": "%",
                },
                "daily": {
                    "time": ["2026-11-29", "2026-11-30"],
                    "weather_code": [63, 0],
                    "temperature_2m_max": [31.0, 32.0],
                    "temperature_2m_min": [25.0, 24.5],
                    "precipitation_probability_max": [60, 0],
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        data = await fetch_daily_forecast("Chennai", days=2, country="India", client=client)

    assert data["location"] == "Chennai"
    assert data["timezone"] == "Asia/Kolkata"
    assert len(data["forecast"]) == 2
    assert data["forecast"][0] == {
        "date": "2026-11-29",
        "temperature_max": 31.0,
        "temperature_min": 25.0,
        "precipitation_probability": 60,
        "weather_condition": "Moderate rain",
    }
    assert data["forecast"][1]["precipitation_probability"] == 0
    assert data["forecast"][1]["weather_condition"] == "Clear sky"


@pytest.mark.asyncio
async def test_fetch_daily_forecast_validates_bounds() -> None:
    with pytest.raises(InvalidInputError):
        await fetch_daily_forecast("Chennai", days=0)
    with pytest.raises(InvalidInputError):
        await fetch_daily_forecast("Chennai", days=8)
    with pytest.raises(InvalidInputError):
        await fetch_daily_forecast("Chennai", days=True)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_fetch_hourly_forecast_slices_from_current_hour() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "geocoding-api" in str(request.url):
            return httpx.Response(200, json=_geo_result("Mumbai"))
        assert request.url.params["timezone"] == "auto"
        return httpx.Response(
            200,
            json={
                "timezone": "Asia/Kolkata",
                "current": {"time": "2026-11-28T09:15"},
                "hourly": {
                    "time": [
                        "2026-11-28T08:00",
                        "2026-11-28T09:00",
                        "2026-11-28T10:00",
                        "2026-11-28T11:00",
                    ],
                    "temperature_2m": [27.0, 29.0, 30.0, 31.0],
                    "precipitation_probability": [10, 20, 0, 5],
                    "weather_code": [1, 2, 0, 0],
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        data = await fetch_hourly_forecast("Mumbai", hours=2, country="India", client=client)

    assert data["location"] == "Mumbai"
    assert len(data["hourly_forecast"]) == 2
    assert data["hourly_forecast"][0] == {
        "time": "2026-11-28T09:00",
        "temperature": 29.0,
        "precipitation_probability": 20,
        "weather_condition": "Partly cloudy",
    }
    assert data["hourly_forecast"][1]["precipitation_probability"] == 0


@pytest.mark.asyncio
async def test_fetch_hourly_forecast_validates_bounds() -> None:
    with pytest.raises(InvalidInputError):
        await fetch_hourly_forecast("Mumbai", hours=0)
    with pytest.raises(InvalidInputError):
        await fetch_hourly_forecast("Mumbai", hours=169)
