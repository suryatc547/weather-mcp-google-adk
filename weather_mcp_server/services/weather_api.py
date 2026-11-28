"""Open-Meteo Forecast API client and weather response normalization."""

import math
import os
from typing import Any

import httpx
from dotenv import load_dotenv

from weather_mcp_server.services.errors import InvalidInputError, UpstreamServiceError
from weather_mcp_server.services.geocoding import resolve_single_location
from weather_mcp_server.services.http_client import fetch_json
from weather_mcp_server.utils.weather_codes import describe_weather_code

load_dotenv()

DEFAULT_WEATHER_API_BASE_URL = "https://api.open-meteo.com/v1/forecast"
MAX_FORECAST_DAYS = 7
MAX_FORECAST_HOURS = 168

CURRENT_FIELDS = (
    "temperature_2m,relative_humidity_2m,apparent_temperature,"
    "is_day,precipitation,rain,weather_code,wind_speed_10m"
)
HOURLY_FIELDS = "temperature_2m,precipitation_probability,weather_code"
DAILY_FIELDS = (
    "weather_code,temperature_2m_max,temperature_2m_min,"
    "sunrise,sunset,precipitation_probability_max"
)


def _get_weather_url() -> str:
    return os.getenv("WEATHER_API_BASE_URL", DEFAULT_WEATHER_API_BASE_URL)


def _validate_int_range(value: Any, *, name: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidInputError(f"Parameter '{name}' must be an integer between {minimum} and {maximum}.")
    if not minimum <= value <= maximum:
        raise InvalidInputError(f"Parameter '{name}' must be between {minimum} and {maximum}.")
    return value


def _safe_list_get(values: Any, index: int) -> Any:
    if not isinstance(values, list) or index >= len(values):
        return None
    return values[index]


async def fetch_current_weather(
    city: str,
    country: str | None = None,
    *,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """Fetch and normalize current weather conditions for a city."""
    location = await resolve_single_location(city, country=country, client=client)
    payload = await fetch_json(
        _get_weather_url(),
        params={
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": CURRENT_FIELDS,
            "timezone": "auto",
        },
        client=client,
    )

    current = payload.get("current")
    if not isinstance(current, dict):
        raise UpstreamServiceError("Weather provider response is missing current conditions data.")

    current_units = payload.get("current_units") if isinstance(payload.get("current_units"), dict) else {}
    weather_code = current.get("weather_code")

    result: dict[str, Any] = {
        "location": location.get("name"),
        "country": location.get("country"),
        "temperature": current.get("temperature_2m"),
        "feels_like": current.get("apparent_temperature"),
        "humidity": current.get("relative_humidity_2m"),
        "wind_speed": current.get("wind_speed_10m"),
        "precipitation": current.get("precipitation"),
        "weather_condition": describe_weather_code(weather_code),
        "timezone": payload.get("timezone") or location.get("timezone"),
        "observed_at": current.get("time"),
    }
    if location.get("admin1"):
        result["admin1"] = location["admin1"]
    if current_units:
        result["units"] = {
            "temperature": current_units.get("temperature_2m"),
            "feels_like": current_units.get("apparent_temperature"),
            "humidity": current_units.get("relative_humidity_2m"),
            "wind_speed": current_units.get("wind_speed_10m"),
            "precipitation": current_units.get("precipitation"),
        }
    return result


async def fetch_daily_forecast(
    city: str,
    days: int = 5,
    country: str | None = None,
    *,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """Fetch and normalize a multi-day daily weather forecast (1 to 7 days)."""
    validated_days = _validate_int_range(days, name="days", minimum=1, maximum=MAX_FORECAST_DAYS)
    location = await resolve_single_location(city, country=country, client=client)
    payload = await fetch_json(
        _get_weather_url(),
        params={
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "daily": DAILY_FIELDS,
            "timezone": "auto",
            "forecast_days": validated_days,
        },
        client=client,
    )

    daily = payload.get("daily")
    if not isinstance(daily, dict) or not isinstance(daily.get("time"), list):
        raise UpstreamServiceError("Weather provider response is missing daily forecast data.")

    dates = daily["time"]
    codes = daily.get("weather_code")
    max_temps = daily.get("temperature_2m_max")
    min_temps = daily.get("temperature_2m_min")
    precip_probs = daily.get("precipitation_probability_max")
    sunrises = daily.get("sunrise")
    sunsets = daily.get("sunset")

    forecast = []
    for idx, date_str in enumerate(dates[:validated_days]):
        code = _safe_list_get(codes, idx)
        entry: dict[str, Any] = {
            "date": date_str,
            "temperature_max": _safe_list_get(max_temps, idx),
            "temperature_min": _safe_list_get(min_temps, idx),
            "precipitation_probability": _safe_list_get(precip_probs, idx),
            "weather_condition": describe_weather_code(code),
        }
        sunrise = _safe_list_get(sunrises, idx)
        sunset = _safe_list_get(sunsets, idx)
        if sunrise is not None:
            entry["sunrise"] = sunrise
        if sunset is not None:
            entry["sunset"] = sunset
        forecast.append(entry)

    daily_units = payload.get("daily_units") if isinstance(payload.get("daily_units"), dict) else {}
    result: dict[str, Any] = {
        "location": location.get("name"),
        "country": location.get("country"),
        "timezone": payload.get("timezone") or location.get("timezone"),
        "forecast": forecast,
    }
    if daily_units:
        result["units"] = {
            "temperature_max": daily_units.get("temperature_2m_max"),
            "temperature_min": daily_units.get("temperature_2m_min"),
            "precipitation_probability": daily_units.get("precipitation_probability_max"),
        }
    return result


async def fetch_hourly_forecast(
    city: str,
    hours: int = 12,
    country: str | None = None,
    *,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """Fetch and normalize an hourly weather forecast (1 to 168 hours)."""
    validated_hours = _validate_int_range(hours, name="hours", minimum=1, maximum=MAX_FORECAST_HOURS)
    location = await resolve_single_location(city, country=country, client=client)

    forecast_days = min(MAX_FORECAST_DAYS, math.ceil(validated_hours / 24) + 1)
    payload = await fetch_json(
        _get_weather_url(),
        params={
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": "weather_code",
            "hourly": HOURLY_FIELDS,
            "timezone": "auto",
            "forecast_days": forecast_days,
        },
        client=client,
    )

    hourly = payload.get("hourly")
    if not isinstance(hourly, dict) or not isinstance(hourly.get("time"), list):
        raise UpstreamServiceError("Weather provider response is missing hourly forecast data.")

    times: list[str] = hourly["time"]
    temps = hourly.get("temperature_2m")
    precip_probs = hourly.get("precipitation_probability")
    codes = hourly.get("weather_code")

    start_idx = 0
    current = payload.get("current")
    if isinstance(current, dict) and isinstance(current.get("time"), str):
        current_hour_prefix = current["time"][:13]
        for idx, slot in enumerate(times):
            if isinstance(slot, str) and slot[:13] >= current_hour_prefix:
                start_idx = idx
                break

    hourly_forecast = []
    end_idx = min(len(times), start_idx + validated_hours)
    for idx in range(start_idx, end_idx):
        code = _safe_list_get(codes, idx)
        hourly_forecast.append(
            {
                "time": times[idx],
                "temperature": _safe_list_get(temps, idx),
                "precipitation_probability": _safe_list_get(precip_probs, idx),
                "weather_condition": describe_weather_code(code),
            }
        )

    hourly_units = payload.get("hourly_units") if isinstance(payload.get("hourly_units"), dict) else {}
    result: dict[str, Any] = {
        "location": location.get("name"),
        "country": location.get("country"),
        "timezone": payload.get("timezone") or location.get("timezone"),
        "hourly_forecast": hourly_forecast,
    }
    if hourly_units:
        result["units"] = {
            "temperature": hourly_units.get("temperature_2m"),
            "precipitation_probability": hourly_units.get("precipitation_probability"),
        }
    return result
