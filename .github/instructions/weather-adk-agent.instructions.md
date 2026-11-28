---
applyTo: "weather_adk_agent/**"
---

# Weather ADK Agent Instructions

Follow `weather_mcp_google_adk_integration_plan.md` and consult `.agents/skills/adk-agent-builder/SKILL.md` and `.agents/skills/adk-debug/SKILL.md`.

## Structure & Imports

- `prompts.py`: Store the system instruction string separately from agent instantiation.
- `agent.py`: Load `MCP_SERVER_URL` (default `http://localhost:8080/mcp`) and `GOOGLE_API_KEY` via `python-dotenv`, configure `McpToolset` with `StreamableHTTPConnectionParams`, and expose `root_agent`.
- Verify exact imports against the installed `google-adk` version. Prefer `from google.adk.agents import LlmAgent` (or `from google.adk import Agent`) and `from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams` (avoid deprecated `MCPToolset`).

## Behavioral Guardrails

- The ADK agent MUST retrieve weather and location data exclusively via the MCP tools exposed by `McpToolset`. Never call Open-Meteo from `weather_adk_agent/`.
- Prompt instructions must enforce:
  - Ask for a location if omitted.
  - Ask the user to clarify when multiple cities match.
  - Always include location name and observation/forecast time in answers.
  - Never invent weather values when tools return errors or missing data.
  - Politely explain the weather-assistant scope for unrelated requests.
