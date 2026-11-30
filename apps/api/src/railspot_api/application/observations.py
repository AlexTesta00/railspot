"""Passenger observations: anonymous reports at a station, and their retention.

Intake (D-0058, D-0060, D-0061)
    A report names a catalogue station, a public train number and what the passenger saw: the
    track, and for a coach position the sector where the train's front or a numbered coach stopped.
    It is accepted only with the confirmation of the current notice (:data:`NOTICE_VERSION`) and
    only for a run of that number due at that station around now: a run whose scheduled arrival or
    departure there lies within :data:`DUE_WINDOW` of the moment the report arrives, on today's or
    yesterday's service date (runs after midnight belong to the day before). No run, or more than
    one, refuses the report: RailSpot never guesses which run a passenger meant.

Retention (D-0059)
    Reports are deleted by RailSpot itself once their twelve months have passed: the API does it
    every :data:`PURGE_EVERY`, and ``railspot-api purge-observations`` does it on demand.
"""

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol
from uuid import uuid4
from zoneinfo import ZoneInfo
lazy from collections.abc import Callable
lazy from datetime import datetime

from railspot_api.application.connections import at_station
from railspot_api.application.errors import InvalidQueryError, NotFoundError
from railspot_api.domain.observations import Observation, ObservedRun
lazy from railspot_api.application.catalogue import StationRepository
lazy from railspot_api.application.timetable import TimetableQueries
lazy from railspot_api.domain.observations import CoachPosition
lazy from railspot_api.domain.stations import Station

NOTICE_VERSION = "2026-11-30"
"""The version of the notice passengers confirm; a new text of the notice needs a new version."""
DUE_WINDOW = timedelta(hours=2)
"""How far from now a run's scheduled time at the station may be for a report to name it."""
PURGE_EVERY = timedelta(hours=6)
"""How often the API deletes expired reports: a report outlives its retention by at most this."""
ITALIAN_TIME = ZoneInfo("Europe/Rome")
"""The time zone of the service dates of the pilot (every imported timetable is Italian)."""


class OutdatedNoticeError(InvalidQueryError):
    """The passenger confirmed another version of the notice than the current one."""

    problem_type = "urn:railspot:problem:outdated-notice"


class NoRunDueError(InvalidQueryError):
    """No run of the number is due at the station around now."""

    problem_type = "urn:railspot:problem:no-run-due"


class AmbiguousRunError(InvalidQueryError):
    """Several runs of the number are due at the station around now."""

    problem_type = "urn:railspot:problem:ambiguous-run"


@dataclass(frozen=True, slots=True, kw_only=True)
class Report:
    """What a passenger sends, before RailSpot identifies the run."""

    station_id: str
    number: str
    track: str
    position: CoachPosition | None
    notice: str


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
    """The use cases of passenger observations (module documentation)."""

    def __init__(
        self,
        *,
        store: ObservationRepository,
        runs: TimetableQueries,
        stations: StationRepository,
        clock: Callable[[], datetime],
    ) -> None:
        """Keep reports in ``store``, about runs and stations of the given use cases."""
        self._store = store
        self._runs = runs
        self._stations = stations
        self._clock = clock

    async def report(self, report: Report) -> Observation:
        """Identify the run ``report`` is about and keep it.

        Raises:
            OutdatedNoticeError: if the passenger confirmed another notice.
            NotFoundError: if the station is not in the catalogue.
            NoRunDueError: if no run of the number is due at the station around now.
            AmbiguousRunError: if several are.
            DomainError: if a value of the report is malformed.
            UnavailableError: if the store cannot be reached.
        """
        if report.notice != NOTICE_VERSION:
            message = f"the notice {report.notice!r} is not the current one, {NOTICE_VERSION!r}"
            raise OutdatedNoticeError(message)
        station = await self._stations.get(report.station_id)
        if station is None:
            raise NotFoundError(resource="station", identifier=report.station_id)
        now = self._clock()
        observation = Observation(
            id=uuid4(),
            station_id=station.id,
            run=await self._due_run(report.number, station, now),
            track=report.track,
            position=report.position,
            received_at=now,
            notice=report.notice,
        )
        await self._store.add(observation)
        return observation

    async def _due_run(self, number: str, station: Station, now: datetime) -> ObservedRun:
        """The one run of ``number`` due at ``station`` within :data:`DUE_WINDOW` of ``now``."""
        today = now.astimezone(ITALIAN_TIME).date()
        due: set[ObservedRun] = set()
        for service_date in (today - timedelta(days=1), today):
            answer = await self._runs.train_runs(number, service_date)
            for run in answer.runs:
                times = [
                    moment
                    for call in run.calls
                    if at_station(call, station)
                    for moment in (call.arrival, call.departure)
                    if moment is not None
                ]
                if any(abs(moment - now) <= DUE_WINDOW for moment in times):
                    due.add(
                        ObservedRun(
                            timetable=run.provenance.source,
                            trip_id=run.trip_id,
                            service_date=service_date,
                            number=answer.number,
                        )
                    )
        if not due:
            message = f"no run of train {number} is due at {station.id} around now"
            raise NoRunDueError(message)
        if len(due) > 1:
            message = f"{len(due)} runs of train {number} are due at {station.id} around now"
            raise AmbiguousRunError(message)
        return due.pop()


class ObservationRetention:
    """Deletes the reports whose twelve months have passed (D-0059)."""

    def __init__(self, *, store: ObservationRepository, clock: Callable[[], datetime]) -> None:
        """Delete from ``store`` by the time of ``clock``."""
        self._store = store
        self._clock = clock

    async def purge(self) -> int:
        """Delete the reports whose retention has ended; the number deleted.

        Raises:
            UnavailableError: if the store cannot be reached.
        """
        return await self._store.purge(self._clock())
