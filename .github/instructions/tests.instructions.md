---
applyTo: "tests/**"
---

# Testing Instructions

Use `uv run pytest` with `pytest` and `pytest-asyncio`. Follow the layered testing order in `weather_mcp_google_adk_integration_plan.md`:

1. **Service-layer unit tests (`test_location.py`, `test_current_weather.py`, `test_forecast.py`):**
   - Mock HTTPX transport/responses (`httpx.MockTransport` or monkeypatch) so unit tests run offline and deterministically without hitting live Open-Meteo endpoints.
   - Assert normalized output fields, `timezone=auto` parameter passing, WMO code mapping, `None` vs `0` preservation, out-of-range duration validation, ambiguous city handling, unknown cities, timeouts, and malformed provider JSON.
2. **MCP server tests (`test_mcp_server.py`):**
   - Verify tool registration, descriptions, and schemas for all four tools (`search_location`, `get_current_weather`, `get_weather_forecast`, `get_hourly_forecast`) using FastMCP's in-process `Client`.
   - Test both successful normalized tool responses and client-visible errors for invalid inputs or upstream failures.
