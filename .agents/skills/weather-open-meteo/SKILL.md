---
name: weather-open-meteo
description: >-
  Domain contracts, Open-Meteo Geocoding and Forecast API parameters, WMO
  weather code mapping, and normalized JSON tool schemas for the Weather
  Intelligence Assistant MCP server. Use when creating, updating, or testing
  weather_mcp_server services, tools, or weather data normalization.
---

# Weather Open-Meteo & MCP Contracts

Reference implementation plan: [weather_mcp_google_adk_integration_plan.md](../../../weather_mcp_google_adk_integration_plan.md).

## Open-Meteo Endpoints

No API key is required for the public Open-Meteo endpoints used in this repo.
Read base URLs from environment variables with defaults:

- **Geocoding (`GEOCODING_API_BASE_URL`):** `https://geocoding-api.open-meteo.com/v1/search`
  - Query params: `name=<city>`, `count=5`, `language=en`, `format=json`
  - Optional filtering by `country` when provided by the caller.
- **Forecast (`WEATHER_API_BASE_URL`):** `https://api.open-meteo.com/v1/forecast`
  - Always pass geocoded `latitude` and `longitude` plus `timezone=auto`.
  - Current fields: `temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,rain,weather_code,wind_speed_10m`
  - Hourly fields: `temperature_2m,precipitation_probability,weather_code`
  - Daily fields: `weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,precipitation_probability_max`

## Normalized MCP Tool Contracts

Expose these four tools via FastMCP (`weather_mcp_server/tools/`):

1. **`search_location(city: str, country: str | None = None)`**
   - Returns `{"matches": [{"name", "country", "latitude", "longitude", "timezone", ...}]}`.
   - Return a clear location-not-found result when `results` is empty.
2. **`get_current_weather(city: str, country: str | None = None)`**
   - Resolves location first; if multiple plausible matches exist, return disambiguation info instead of guessing.
   - Returns normalized fields: `location`, `country`, `temperature`, `feels_like`, `humidity`, `wind_speed`, `precipitation`, `weather_condition`, `timezone`, `observed_at`.
3. **`get_weather_forecast(city: str, days: int = 5, country: str | None = None)`**
   - Validate `days` within supported bounds (`1 <= days <= 7` initially).
   - Returns `{"location": ..., "forecast": [{"date", "temperature_max", "temperature_min", "precipitation_probability", "weather_condition"}]}` (include `timezone` where relevant).
4. **`get_hourly_forecast(city: str, hours: int = 12, country: str | None = None)`**
   - Validate `hours` within a sensible positive range (e.g., `1 <= hours <= 168`, aligned with max 7 forecast days).
   - Returns `{"location": ..., "hourly_forecast": [{"time", "temperature", "precipitation_probability", "weather_condition"}]}`.

## Normalization & Error Rules

- Map numeric WMO `weather_code` values in `weather_mcp_server/utils/weather_codes.py` to readable strings (handle unknown codes safely).
- Distinguish `None` (missing field) from `0` / `0.0` (measured zero).
- Preserve units and timestamps from Open-Meteo rather than altering values silently.
- Handle HTTP timeouts, rate limits (bounded backoff only on transient errors), and malformed payloads without exposing raw stack traces to end users.
