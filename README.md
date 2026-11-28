# Weather Intelligence Assistant

An AI-powered weather assistant built with **FastMCP**, **Open-Meteo**, **HTTPX**, and **Google ADK** (`LlmAgent` + `McpToolset`) communicating over **Streamable HTTP**.

## Project Structure

- `weather_mcp_server/` — Standalone FastMCP server (`server.py`), MCP tools (`tools/`), async Open-Meteo services (`services/`), and WMO weather code mapping (`utils/`).
- `weather_adk_agent/` — Google ADK agent (`agent.py`) and instructions (`prompts.py`) connected via `McpToolset`.
- `tests/` — Service-layer unit tests, FastMCP in-process client tests, and ADK agent wiring tests.

## Setup

1. Install dependencies with `uv`:

   ```bash
   uv sync
   ```

2. Create a `.env` file from `.env.example` and add your Gemini API key:

   ```bash
   cp .env.example .env
   ```

## Running

1. Start the Weather MCP server (Streamable HTTP on `http://localhost:8080/mcp`):

   ```bash
   uv run python -m weather_mcp_server.server
   ```

2. Inspect tools independently using FastMCP CLI:

   ```bash
   uv run python -m fastmcp.cli list http://localhost:8080/mcp --auth none
   uv run python -m fastmcp.cli call http://localhost:8080/mcp get_current_weather city=Bengaluru country=India --auth none
   ```

3. Run the Google ADK agent (in a separate terminal while the MCP server is running):

   ```bash
   uv run python -m google.adk.cli run weather_adk_agent
   # or launch the dev web UI:
   uv run python -m google.adk.cli web .
   ```

> **Windows note:** If Windows Application Control (`os error 4551`) blocks `.venv\Scripts\*.exe` shims (`adk`, `fastmcp`, `pytest`), invoke them via `uv run python -m ...` as shown above.

## Testing

```bash
uv run python -m pytest -v
```

## License

This project is licensed under the [MIT License](./LICENSE).

