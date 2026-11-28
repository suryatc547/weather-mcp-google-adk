"""Shared async HTTPX helper with explicit timeouts and bounded retries."""

import asyncio
from typing import Any

import httpx

from weather_mcp_server.services.errors import UpstreamServiceError

DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_MAX_RETRIES = 2
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


async def fetch_json(
    url: str,
    params: dict[str, Any],
    *,
    client: httpx.AsyncClient | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> dict[str, Any]:
    """Perform a GET request and return parsed JSON with bounded retries on transient errors."""
    owns_client = client is None
    active_client = client or httpx.AsyncClient(timeout=timeout)
    try:
        for attempt in range(max_retries + 1):
            try:
                response = await active_client.get(url, params=params, timeout=timeout)
            except httpx.TimeoutException as exc:
                if attempt < max_retries:
                    await asyncio.sleep(0.25 * (2**attempt))
                    continue
                raise UpstreamServiceError(
                    "Weather provider request timed out. Please try again shortly."
                ) from exc
            except httpx.HTTPError as exc:
                if attempt < max_retries:
                    await asyncio.sleep(0.25 * (2**attempt))
                    continue
                raise UpstreamServiceError(
                    "Unable to reach the weather provider right now."
                ) from exc

            if response.status_code in RETRYABLE_STATUS_CODES and attempt < max_retries:
                await asyncio.sleep(0.25 * (2**attempt))
                continue

            if response.status_code >= 400:
                raise UpstreamServiceError(
                    f"Weather provider returned an error (HTTP {response.status_code})."
                )

            try:
                payload = response.json()
            except ValueError as exc:
                raise UpstreamServiceError(
                    "Weather provider returned an unreadable response."
                ) from exc

            if not isinstance(payload, dict):
                raise UpstreamServiceError(
                    "Weather provider returned an unexpected response format."
                )
            return payload

        raise UpstreamServiceError("Weather provider request failed after retries.")
    finally:
        if owns_client:
            await active_client.aclose()
