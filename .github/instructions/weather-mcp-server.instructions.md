---
applyTo: "weather_mcp_server/**"
---

# Weather MCP Server Instructions

Follow the design in `weather_mcp_google_adk_integration_plan.md` and consult `.agents/skills/fastmcp-server/SKILL.md`, `.agents/skills/mcp-builder/SKILL.md`, and `.agents/skills/weather-open-meteo/SKILL.md`.

## Module Boundaries

- `server.py`: Initialize the standalone `fastmcp.FastMCP` server, configure Streamable HTTP transport (default target `http://localhost:8080/mcp`), and register the four tools (`search_location`, `get_current_weather`, `get_weather_forecast`, `get_hourly_forecast`).
- `tools/*.py`: Validate inputs (types, bounds such as max 7 forecast days), call `services/`, and return normalized structured dicts/models. Do not place raw HTTPX calls here.
- `services/geocoding.py` & `services/weather_api.py`: Perform async HTTPX calls to Open-Meteo, handle timeouts/HTTP errors, and normalize provider JSON.
- `utils/weather_codes.py`: Map numeric WMO weather codes to concise human-readable descriptions.

## Implementation Rules

- Use the standalone `fastmcp` package (`from fastmcp import FastMCP`), not `mcp.server.fastmcp`, and verify signatures against the installed version.
- Use `httpx.AsyncClient` with explicit timeouts. Retry only transient network/rate-limit errors with bounded backoff; do not retry 4xx/validation errors.
- Distinguish missing/`None` fields from `0` (e.g., `precipitation=0.0` vs unavailable).
- Never hardcode city coordinates or silently guess when multiple plausible geocoding matches exist.
- Return clear, actionable client-facing tool errors (e.g., `ToolError` from `fastmcp.exceptions`) without leaking raw stack traces or internal URLs/secrets.
