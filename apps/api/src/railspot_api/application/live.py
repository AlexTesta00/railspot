"""Live data: why a live source could not be read (provider contract §6)."""

from enum import StrEnum


class FailureKind(StrEnum):
    """Why a live source could not be read."""

    UNAVAILABLE = "unavailable"
    """No usable answer: a network error, a timeout or a server error."""
    RATE_LIMITED = "rate-limited"
    """The source asked RailSpot to slow down."""
    UNAUTHORIZED = "unauthorized"
    """The source refused RailSpot's credentials or access."""
    INVALID_PAYLOAD = "invalid-payload"
    """The answer is not a well-formed document of the source's format."""
    OUT_OF_CONTRACT = "out-of-contract"
    """The answer breaks what RailSpot relies on: an unsupported version or form, a time in the
    future, an unexpected status, a redirect off the allowed hosts, an oversized body."""


class LiveSourceError(Exception):
    """A live source could not be read; ``kind`` says why and ``detail`` how."""

    def __init__(self, kind: FailureKind, detail: str) -> None:
        """Keep the kind and the detail of the failure."""
        super().__init__(f"{kind.value}: {detail}")
        self.kind = kind
        self.detail = detail
