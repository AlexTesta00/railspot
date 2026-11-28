"""Small validation helpers shared by the domain value objects."""

import re
from datetime import UTC, datetime

from railspot_api.domain.errors import DomainError

_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_HTTPS_URL = re.compile(r"https://\S+")


def require_slug(value: str, what: str) -> str:
    """Return ``value`` if it is a lower-case kebab-case identifier assigned by RailSpot."""
    if not _SLUG.fullmatch(value):
        message = f"{what} must be lower-case kebab-case, got {value!r}"
        raise DomainError(message)
    return value


def require_text(value: str, what: str) -> str:
    """Return ``value`` if it contains something other than white space."""
    if not value.strip():
        message = f"{what} must not be empty"
        raise DomainError(message)
    return value


def require_https_url(value: str, what: str) -> str:
    """Return ``value`` if it is an absolute HTTPS URL without white space."""
    if not _HTTPS_URL.fullmatch(value):
        message = f"{what} must be an absolute HTTPS URL, got {value!r}"
        raise DomainError(message)
    return value


def require_utc(value: datetime, what: str) -> datetime:
    """Return ``value`` converted to UTC; naive datetimes are rejected, never guessed."""
    if value.tzinfo is None or value.utcoffset() is None:
        message = f"{what} must be timezone-aware, got {value.isoformat()}"
        raise DomainError(message)
    return value.astimezone(UTC)
