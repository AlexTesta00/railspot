"""Train-run lookup in the imported timetables."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol
lazy from collections.abc import Collection
lazy from datetime import date, datetime
lazy from zoneinfo import ZoneInfo

from railspot_api.domain.errors import DomainError
from railspot_api.domain.provenance import Known, Provenance, Status
from railspot_api.domain.service_time import reference_instant
from railspot_api.domain.timetable import normalise_train_number, run_on
lazy from railspot_api.application.catalogue import Attribution, SourceRepository
lazy from railspot_api.application.live import LiveData, LiveRunView
lazy from railspot_api.domain.provenance import Sourced
lazy from railspot_api.domain.service_time import ServiceTime
lazy from railspot_api.domain.timetable import ScheduledTrip, TrainRun

_ONE_DAY = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class Timetable:
    """An imported timetable: its source, when it was obtained, and the service dates it covers."""

    source: str
    retrieved_at: datetime
    first_service_date: date
    last_service_date: date
    timezone: ZoneInfo

    def covers(self, service_date: date) -> bool:
        """Whether ``service_date`` falls within the timetable's service dates."""
        return self.first_service_date <= service_date <= self.last_service_date

    def provenance(self) -> Provenance:
        """Provenance of the runs built from this timetable.

        The validity spans the service days the timetable covers, from the reference instant of
        the first service date to that of the day after the last one; calls of a run that goes past
        midnight of its service date can therefore fall after ``valid_until``.
        """
        return Provenance(
            source=self.source,
            retrieved_at=self.retrieved_at,
            status=Status.SCHEDULED,
            valid_from=reference_instant(self.first_service_date, self.timezone),
            valid_until=reference_instant(self.last_service_date + _ONE_DAY, self.timezone),
        )


@dataclass(frozen=True, slots=True)
class ScheduledRun:
    """A trip that runs on the requested date, with the timetable it comes from."""

    trip: ScheduledTrip
    timetable: Timetable


class TimetableRepository(Protocol):
    """Reads the imported timetables."""

    async def timetables(self) -> list[Timetable]:
        """Every imported timetable, ordered by source id."""
        ...

    async def scheduled_runs(self, number: str, service_date: date) -> list[ScheduledRun]:
        """Trips with the public ``number`` that run on ``service_date``."""
        ...

    async def departures(
        self,
        stop_ids: Collection[str],
        service_date: date,
        earliest: ServiceTime,
        latest: ServiceTime,
    ) -> list[ScheduledRun]:
        """Trips running on ``service_date`` that leave one of ``stop_ids`` between two times."""
        ...


@dataclass(frozen=True, slots=True)
class TrainRunAnswer:
    """The runs of a number on a date, the timetables consulted and the attributions due.

    ``live`` holds, for each run in the same order, what the live data say about it.
    """

    number: str
    service_date: date
    runs: tuple[TrainRun, ...]
    live: tuple[Sourced[LiveRunView], ...]
    timetables: tuple[Timetable, ...]
    attributions: tuple[Attribution, ...]

    def __post_init__(self) -> None:
        """One live answer per run."""
        if len(self.live) != len(self.runs):
            message = f"{len(self.runs)} runs need as many live answers, got {len(self.live)}"
            raise DomainError(message)


class TimetableQueries:
    """Looks up train runs by public number and service date."""

    def __init__(
        self, timetables: TimetableRepository, sources: SourceRepository, *, live: LiveData
    ) -> None:
        """Read through the given repositories, with the live data of ``live``."""
        self._timetables = timetables
        self._sources = sources
        self._live = live

    async def train_runs(self, number: str, service_date: date) -> TrainRunAnswer:
        """Every run of ``number`` on ``service_date``, possibly none.

        A number can name runs of several lines or operators on one date, so the answer is a list;
        the consulted timetables tell whether an empty answer means "no such run" or "not covered".

        Raises:
            DomainError: if ``number`` is not a valid train number.
        """
        canonical = normalise_train_number(number)
        policy = await self._sources.display_policy()
        scheduled = [
            item
            for item in await self._timetables.scheduled_runs(canonical, service_date)
            if policy.allows(item.timetable.source)
        ]
        runs = tuple(
            run_on(item.trip, service_date, item.timetable.timezone, item.timetable.provenance())
            for item in scheduled
        )
        live = tuple(self._live.of_run(run, policy) for run in runs)
        sources = {item.timetable.source for item in scheduled} | {
            answer.provenance.source for answer in live if isinstance(answer, Known)
        }
        return TrainRunAnswer(
            number=canonical,
            service_date=service_date,
            runs=runs,
            live=live,
            timetables=tuple(
                timetable
                for timetable in await self._timetables.timetables()
                if policy.allows(timetable.source)
            ),
            attributions=tuple(await self._sources.attributions(sources)),
        )
