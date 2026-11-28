# Repository Instructions — Weather Intelligence Assistant

This repository implements the **Weather Intelligence Assistant** described in
[weather_mcp_google_adk_integration_plan.md](./weather_mcp_google_adk_integration_plan.md):
a standalone **FastMCP** server backed by **Open-Meteo** (via async **HTTPX**)
and a **Google ADK** (`LlmAgent` + `McpToolset`) client application communicating
over **Streamable HTTP**.

## Architecture & Strict Boundaries

1. **Two independent applications:**
   - `weather_mcp_server/`: FastMCP server exposing weather capabilities as MCP tools, backed by a dedicated HTTPX service layer that calls Open-Meteo and normalizes responses.
   - `weather_adk_agent/`: Google ADK `LlmAgent` (Gemini) using `McpToolset` with `StreamableHTTPConnectionParams` to discover and invoke tools on `weather_mcp_server`.
2. **Keep concerns separated:**
   - The ADK agent MUST NOT call Open-Meteo directly. All weather-provider logic belongs in `weather_mcp_server/services/`.
   - MCP tool functions in `weather_mcp_server/tools/` validate inputs, invoke service functions, and return normalized structured outputs. Keep HTTP calls and raw provider-response parsing in `services/`.
   - Keep agent instructions in `weather_adk_agent/prompts.py`, separate from agent wiring in `weather_adk_agent/agent.py`.

## Project Layout

```text
weather_mcp_server/
  __init__.py
  server.py                  # Initialize FastMCP and register tools
  tools/
    __init__.py
    location.py              # search_location
    current_weather.py       # get_current_weather
    forecast.py              # get_weather_forecast, get_hourly_forecast
  services/
    __init__.py
    geocoding.py             # Open-Meteo Geocoding API client & normalization
    weather_api.py           # Open-Meteo Forecast API client & normalization
  utils/
    __init__.py
    weather_codes.py         # WMO weather code -> human-readable condition
weather_adk_agent/
  __init__.py
  agent.py                   # Configure root_agent (LlmAgent + McpToolset)
  prompts.py                 # System instructions for the agent
tests/
  test_location.py
  test_current_weather.py
  test_forecast.py
  test_mcp_server.py
```

## Tooling, Dependencies & Environment

- **Python & Package Manager:** Use `uv` (`uv init`, `uv add`, `uv run ...`). Do not introduce `requirements.txt` or bypass `uv` with raw `pip`.
- **Core dependencies:** `fastmcp`, `google-adk`, `httpx`, `python-dotenv`; dev dependencies: `pytest`, `pytest-asyncio`.
- **Version check before editing APIs:** Always verify the installed `fastmcp` and `google-adk` versions in `.venv` / `pyproject.toml` before writing framework code, and use matching APIs (do not mix `mcp.server.fastmcp` with standalone `fastmcp`, or deprecated ADK symbols like `MCPToolset`).
- **Environment variables:** Load config via `python-dotenv`:
  - `GOOGLE_API_KEY` (for Gemini/ADK; Open-Meteo endpoints used here need no key)
  - `WEATHER_API_BASE_URL` (default `https://api.open-meteo.com/v1/forecast`)
  - `GEOCODING_API_BASE_URL` (default `https://geocoding-api.open-meteo.com/v1/search`)
  - `MCP_SERVER_URL` (default `http://localhost:8080/mcp`)
- **Secrets hygiene:** Keep `.env` gitignored; commit `.env.example` with placeholders only.

## Engineering Rules

- **Async I/O & timeouts:** Use `httpx.AsyncClient` with explicit timeouts. Only retry transient failures with bounded backoff; do not retry invalid requests.
- **No hardcoded coordinates:** Always resolve cities dynamically via Open-Meteo geocoding.
- **Ambiguity handling:** If geocoding returns multiple plausible matches, surface them so the user can disambiguate—never silently pick one.
- **Data accuracy:** Use `timezone=auto` on forecast calls. Preserve provider units and timestamps. Distinguish missing/`None` provider fields from `0` (e.g., `0.0` precipitation is valid, `None` means unavailable).
- **Safe error handling:** Never fabricate weather data when the API fails or a city is unknown. Keep internal exceptions/provider details out of user-facing responses while still returning actionable tool error messages.
- **Forecast bounds:** Enforce a validated forecast-day range (start with max 7 days) and clear parameter validation on all four MCP tools.

## Recommended Build & Verification Order

Follow the phased test-first progression from the plan:
1. **Service layer (Phase 1):** Test `geocoding.py`, `weather_api.py`, and `weather_codes.py` independently with `uv run pytest` (mocking HTTPX responses).
2. **MCP server (Phases 2–3):** Start FastMCP with Streamable HTTP transport and test tool discovery, schemas, valid/invalid cities, and error paths using FastMCP's in-memory `Client` or `fastmcp list` / `fastmcp call`.
3. **ADK integration (Phases 4–5):** Run the ADK agent (`adk run` / `adk web`) connected via `McpToolset` to the running MCP server and verify tool selection, multi-city comparison, and disambiguation.
4. **Hardening & deployment (Phase 6):** Geocoding cache, structured logging, bounded retries, Docker, and Cloud Run deployment.

## Available Project Skills (`.agents/skills/`)

Load the relevant skill before making changes in its area:
- `weather-open-meteo` — Open-Meteo endpoints, WMO code mapping, and normalized JSON contracts for the 4 weather MCP tools.
- `fastmcp-server` — Building and testing Python `fastmcp` servers matched to the installed version.
- `fastmcp-client-cli` — Inspecting and calling MCP servers with `fastmcp list` / `fastmcp call`.
- `mcp-builder` — MCP tool naming, schema design, context management, and error-message best practices.
- `adk-agent-builder` — Google ADK `LlmAgent`/`Agent`, `McpToolset`, callbacks, state, and pytest testing.
- `adk-debug` — Debugging ADK agents with `adk run --jsonl` and `adk web`.
- `uv` — Managing Python environments, dependencies, and test/tool execution with `uv`.
