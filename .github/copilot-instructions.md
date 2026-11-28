# GitHub Copilot Repository Instructions

This project builds the **Weather Intelligence Assistant** specified in
[weather_mcp_google_adk_integration_plan.md](../weather_mcp_google_adk_integration_plan.md),
and mirrors the universal conventions in [AGENTS.md](../AGENTS.md).

## Core Architecture

- **`weather_mcp_server/`** — Standalone Python **FastMCP** server (Streamable HTTP) exposing `search_location`, `get_current_weather`, `get_weather_forecast`, and `get_hourly_forecast`. Calls **Open-Meteo** through an async **HTTPX** service layer (`services/geocoding.py`, `services/weather_api.py`).
- **`weather_adk_agent/`** — **Google ADK** `LlmAgent` (Gemini) wired to the MCP server via `McpToolset` and `StreamableHTTPConnectionParams`. Keep prompt text in `prompts.py` and agent setup in `agent.py`.
- **Strict boundary:** Never call Open-Meteo from `weather_adk_agent/`. All weather-provider requests and response normalization live in `weather_mcp_server/services/`.

## Environment & Commands

- Use **`uv`** for all dependency and command execution (`uv add`, `uv run pytest`, `uv run ...`). Never add `requirements.txt` or use raw `pip`.
- Verify installed versions of `fastmcp` and `google-adk` before generating framework-specific imports or server/client boilerplate.
- Never commit `.env` or real secrets; keep `.env.example` updated with placeholder keys (`GOOGLE_API_KEY`, `WEATHER_API_BASE_URL`, `GEOCODING_API_BASE_URL`, `MCP_SERVER_URL`).

## Code & Reliability Standards

- Use `httpx.AsyncClient` with timeouts and safe error handling; distinguish `None` from `0` in weather payloads.
- Always resolve cities via Open-Meteo geocoding (`timezone=auto` for forecasts); surface multiple matches instead of silently picking an ambiguous city.
- Never fabricate weather data on tool/API failure or unknown locations.
- Follow the scoped instructions in `.github/instructions/` and consult `.agents/skills/` (`weather-open-meteo`, `fastmcp-server`, `fastmcp-client-cli`, `mcp-builder`, `adk-agent-builder`, `adk-debug`, `uv`) when working in those areas.
