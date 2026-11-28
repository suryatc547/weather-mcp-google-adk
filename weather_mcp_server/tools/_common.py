"""Shared MCP tool error translation and annotation constants."""

from collections.abc import Awaitable, Callable
from typing import TypeVar

from fastmcp.exceptions import ToolError

from weather_mcp_server.services.errors import WeatherServiceError

T = TypeVar("T")

READ_ONLY_TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": True,
}


async def run_service_call(coro: Awaitable[T]) -> T:
    """Await a service coroutine and translate domain errors into client-facing ToolErrors."""
    try:
        return await coro
    except WeatherServiceError as exc:
        raise ToolError(str(exc)) from exc


ToolRegistrar = Callable[..., None]
