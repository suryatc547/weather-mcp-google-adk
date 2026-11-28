"""Open-Meteo Geocoding API client and location normalization."""

import os
import time
from typing import Any

import httpx
from dotenv import load_dotenv

from weather_mcp_server.services.errors import (
    AmbiguousLocationError,
    InvalidInputError,
    LocationNotFoundError,
    UpstreamServiceError,
)
from weather_mcp_server.services.http_client import fetch_json

load_dotenv()

DEFAULT_GEOCODING_API_BASE_URL = "https://geocoding-api.open-meteo.com/v1/search"
_CACHE_TTL_SECONDS = 900.0
_geocoding_cache: dict[tuple[str, str, int], tuple[float, list[dict[str, Any]]]] = {}


def clear_geocoding_cache() -> None:
    """Clear the in-memory geocoding cache (useful in tests)."""
    _geocoding_cache.clear()


def _get_geocoding_url() -> str:
    return os.getenv("GEOCODING_API_BASE_URL", DEFAULT_GEOCODING_API_BASE_URL)


def _normalize_match(raw: dict[str, Any]) -> dict[str, Any]:
    match: dict[str, Any] = {
        "name": raw.get("name"),
        "country": raw.get("country"),
        "latitude": raw.get("latitude"),
        "longitude": raw.get("longitude"),
        "timezone": raw.get("timezone"),
    }
    if raw.get("admin1"):
        match["admin1"] = raw["admin1"]
    if raw.get("country_code"):
        match["country_code"] = raw["country_code"]
    return match


def _matches_country(raw: dict[str, Any], country_filter: str) -> bool:
    target = country_filter.strip().casefold()
    country_name = str(raw.get("country") or "").strip().casefold()
    country_code = str(raw.get("country_code") or "").strip().casefold()
    return target in (country_name, country_code)


async def search_locations(
    city: str,
    country: str | None = None,
    *,
    count: int = 5,
    client: httpx.AsyncClient | None = None,
    use_cache: bool = True,
) -> list[dict[str, Any]]:
    """Resolve a city name into normalized matching locations via Open-Meteo."""
    if not isinstance(city, str) or not city.strip():
        raise InvalidInputError("Parameter 'city' must be a non-empty string.")
    if country is not None and not isinstance(country, str):
        raise InvalidInputError("Parameter 'country' must be a string when provided.")
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 20:
        raise InvalidInputError("Parameter 'count' must be an integer between 1 and 20.")

    city_clean = city.strip()
    country_clean = country.strip() if country and country.strip() else None
    cache_key = (city_clean.casefold(), (country_clean or "").casefold(), count)

    # Skip cache when a caller injects a custom HTTPX client (e.g. unit tests).
    if use_cache and client is None:
        cached = _geocoding_cache.get(cache_key)
        if cached is not None:
            expires_at, matches = cached
            if time.monotonic() < expires_at:
                return [dict(item) for item in matches]

    payload = await fetch_json(
        _get_geocoding_url(),
        params={
            "name": city_clean,
            "count": count,
            "language": "en",
            "format": "json",
        },
        client=client,
    )

    raw_results = payload.get("results")
    if raw_results is None:
        matches: list[dict[str, Any]] = []
    elif not isinstance(raw_results, list):
        raise UpstreamServiceError("Geocoding provider returned an unexpected 'results' payload.")
    else:
        filtered = [
            item
            for item in raw_results
            if isinstance(item, dict)
            and item.get("latitude") is not None
            and item.get("longitude") is not None
            and (country_clean is None or _matches_country(item, country_clean))
        ]
        matches = [_normalize_match(item) for item in filtered]

    if use_cache and client is None:
        _geocoding_cache[cache_key] = (
            time.monotonic() + _CACHE_TTL_SECONDS,
            [dict(item) for item in matches],
        )

    return matches


async def resolve_single_location(
    city: str,
    country: str | None = None,
    *,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """Resolve a city to a single unambiguous location or raise a clear error."""
    matches = await search_locations(city, country=country, client=client)
    if not matches:
        location_desc = f"{city.strip()}, {country.strip()}" if country and country.strip() else city.strip()
        raise LocationNotFoundError(f"No matching location found for '{location_desc}'.")

    if len(matches) == 1:
        return matches[0]

    city_folded = city.strip().casefold()
    exact_matches = [
        match for match in matches if str(match.get("name") or "").strip().casefold() == city_folded
    ]
    if len(exact_matches) == 1:
        return exact_matches[0]

    raise AmbiguousLocationError(city.strip(), exact_matches or matches)
