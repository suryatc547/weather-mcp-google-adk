"""Google ADK root agent wired to the Weather MCP server via McpToolset."""

import os

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams

from weather_adk_agent.prompts import WEATHER_ASSISTANT_INSTRUCTION

load_dotenv()

DEFAULT_MCP_SERVER_URL = "http://localhost:8080/mcp"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


def create_weather_toolset(server_url: str | None = None) -> McpToolset:
    """Create the McpToolset connected to the Weather MCP server over Streamable HTTP."""
    url = server_url or os.getenv("MCP_SERVER_URL", DEFAULT_MCP_SERVER_URL)
    return McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=url,
            timeout=10.0,
        )
    )


def create_weather_agent(
    *,
    server_url: str | None = None,
    model: str | None = None,
) -> LlmAgent:
    """Create the Weather Intelligence ADK LlmAgent."""
    return LlmAgent(
        name="weather_assistant",
        model=model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
        description="AI-powered weather assistant backed by the Weather MCP server.",
        instruction=WEATHER_ASSISTANT_INSTRUCTION,
        tools=[create_weather_toolset(server_url=server_url)],
    )


root_agent = create_weather_agent()
