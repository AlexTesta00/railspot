"""State of the dependencies the API needs to serve its resources."""

from enum import StrEnum
lazy from collections.abc import Awaitable, Callable


class DependencyState(StrEnum):
    """Whether a dependency can serve requests, or why not."""

    READY = "ready"
    NOT_CONFIGURED = "not-configured"
    UNREACHABLE = "unreachable"
    NOT_MIGRATED = "not-migrated"


type ReadinessCheck = Callable[[], Awaitable[DependencyState]]
"""Reports the current state of the database; built by the composition root."""
