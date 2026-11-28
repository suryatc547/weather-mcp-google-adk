"""Domain exceptions for the Weather Intelligence service layer."""

from typing import Any


class WeatherServiceError(Exception):
    """Base error with a safe, client-facing message."""


class InvalidInputError(WeatherServiceError):
    """Raised when user-supplied parameters fail validation."""


class LocationNotFoundError(WeatherServiceError):
    """Raised when geocoding finds no matching locations."""


class AmbiguousLocationError(WeatherServiceError):
    """Raised when geocoding returns multiple plausible locations."""

    def __init__(self, city: str, matches: list[dict[str, Any]]) -> None:
        self.city = city
        self.matches = matches
        labels = ", ".join(_format_match(match) for match in matches[:5])
        super().__init__(
            f"Multiple locations matched '{city}': {labels}. "
            "Please specify a country or state to disambiguate."
        )


class UpstreamServiceError(WeatherServiceError):
    """Raised on upstream timeouts, HTTP errors, or malformed provider data."""


def _format_match(match: dict[str, Any]) -> str:
    parts = [part for part in (match.get("name"), match.get("admin1"), match.get("country")) if part]
    return ", ".join(str(part) for part in parts) or "Unknown location"
