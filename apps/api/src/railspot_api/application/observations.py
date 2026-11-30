"""Passenger observations: their retention (D-0059).

Reports are deleted by RailSpot itself once their twelve months have passed: the API does it every
:data:`PURGE_EVERY`, and ``railspot-api purge-observations`` does it on demand.
"""

from datetime import timedelta
from typing import Protocol
lazy from collections.abc import Callable
lazy from datetime import datetime

lazy from railspot_api.domain.observations import Observation

PURGE_EVERY = timedelta(hours=6)
"""How often the API deletes expired reports: a report outlives its retention by at most this."""


class ObservationRepository(Protocol):
    """Keeps the reports."""

    async def add(self, observation: Observation) -> None:
        """Store ``observation``.

        Raises:
            UnavailableError: if the store cannot be reached.
        """
        ...

    async def purge(self, now: datetime) -> int:
        """Delete the reports whose retention ended by ``now``; the number deleted.

        Raises:
            UnavailableError: if the store cannot be reached.
        """
        ...


class Observations:
    """The use cases of passenger observations."""

    def __init__(self, *, store: ObservationRepository, clock: Callable[[], datetime]) -> None:
        """Keep reports in ``store``, timed by ``clock``."""
        self._store = store
        self._clock = clock

    async def purge(self) -> int:
        """Delete the reports whose retention has ended; the number deleted.

        Raises:
            UnavailableError: if the store cannot be reached.
        """
        return await self._store.purge(self._clock())
