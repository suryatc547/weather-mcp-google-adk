"""Unit tests for the Weather Intelligence Google ADK agent configuration."""

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams

import weather_adk_agent
from weather_adk_agent.agent import create_weather_agent, root_agent
from weather_adk_agent.prompts import WEATHER_ASSISTANT_INSTRUCTION


def test_package_exports_agent_module() -> None:
    assert hasattr(weather_adk_agent, "agent")
    assert weather_adk_agent.agent.root_agent is root_agent


def test_root_agent_wiring_and_instructions() -> None:
    assert isinstance(root_agent, LlmAgent)
    assert root_agent.name == "weather_assistant"
    assert root_agent.instruction == WEATHER_ASSISTANT_INSTRUCTION
    assert len(root_agent.tools) == 1

    toolset = root_agent.tools[0]
    assert isinstance(toolset, McpToolset)
    assert isinstance(toolset._connection_params, StreamableHTTPConnectionParams)
    assert toolset._connection_params.url == "http://localhost:8080/mcp"


def test_create_weather_agent_respects_custom_url_and_model() -> None:
    custom = create_weather_agent(
        server_url="http://127.0.0.1:9090/mcp",
        model="gemini-2.5-pro",
    )
    assert custom.model == "gemini-2.5-pro"
    assert custom.tools[0]._connection_params.url == "http://127.0.0.1:9090/mcp"
