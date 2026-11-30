"""An in-memory store of passenger observations for the tests; every report in it is synthetic."""

lazy from datetime import datetime

from railspot_api.application.errors import UnavailableError
lazy from railspot_api.domain.observations import Observation


class MemoryObservationStore:
    """Keeps reports in a list, or fails as an unreachable database."""

    def __init__(self, *, available: bool = True) -> None:
        """Start empty; ``available`` false makes every call fail."""
        self.available = available
        self.reports: list[Observation] = []
        self.purges: list[datetime] = []

    def _require_available(self) -> None:
        if not self.available:
            message = "the database is unavailable"
            raise UnavailableError(message)

    async def add(self, observation: Observation) -> None:
        """Keep ``observation``."""
        self._require_available()
        self.reports.append(observation)

    async def purge(self, now: datetime) -> int:
        """Drop the reports whose retention ended by ``now``."""
        self._require_available()
        self.purges.append(now)
        kept = [report for report in self.reports if report.kept_until > now]
        deleted = len(self.reports) - len(kept)
        self.reports = kept
        return deleted
