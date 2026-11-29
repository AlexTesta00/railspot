"""Coach positions at a stop of a train run: the geometric engine over sourced inputs (ADR-0014).

The positions need three inputs for each call: the formations the train may run with, where its
front may stop and which way it travels, and the axis of its platform. Each input is sourced; the
positions are computed only when all three are known and may be shown, and are otherwise an
unknown that gives every missing input's reason. On 2026-11-29 no source provides any of them
(ADR-0010), so every real call answers with unknowns.
"""

from dataclasses import dataclass
from typing import Protocol
lazy from collections.abc import Callable, Sequence
lazy from datetime import date, datetime

from railspot_api.domain.checks import require_text
from railspot_api.domain.errors import DomainError
from railspot_api.domain.placement import Hypothesis, predict
from railspot_api.domain.provenance import Known, Provenance, Status, Unknown, sources_of
lazy from railspot_api.application.catalogue import Attribution, SourceRepository
lazy from railspot_api.application.timetable import Timetable, TimetableQueries
lazy from railspot_api.domain.formation import Formation
lazy from railspot_api.domain.placement import Placement, StoppingPosition
lazy from railspot_api.domain.platform import PlatformAxis
lazy from railspot_api.domain.provenance import Sourced
lazy from railspot_api.domain.timetable import Call, TrainRun

ENGINE_SOURCE = "railspot-geometric-engine"
"""Registry entry of the positions RailSpot computes."""

FORMATIONS_NOT_COVERED = Unknown(
    "Formation is not covered: no authorized source publishes the formation of a run "
    "(see the coverage register)."
)
STOPPING_POSITIONS_NOT_COVERED = Unknown(
    "Stopping positions are not covered: no source states where trains stop along the platforms "
    "(see the coverage register)."
)
NEEDS = "Coach positions need the formation, the stopping position and the platform."
NOT_VALID_TOGETHER = (
    "The formation, the stopping position and the platform are not valid at the same time."
)
PLATFORM_AXIS_NOT_COVERED = Unknown(
    "Platform geometry is not covered: the platform of the call is not known, and RailSpot holds "
    "no geometry of it that it may show (see the coverage register)."
)


@dataclass(frozen=True, slots=True)
class Alternative[T]:
    """One of the values a source leaves open, with the label that names it in the answer."""

    label: str
    value: T

    def __post_init__(self) -> None:
        """An alternative has a label."""
        require_text(self.label, "alternative label")


def _require_alternatives(alternatives: Sourced[Sequence[Alternative[object]]], what: str) -> None:
    if not isinstance(alternatives, Known):
        return
    labels = [alternative.label for alternative in alternatives.value]
    if not labels:
        message = f"known {what} need at least one alternative"
        raise DomainError(message)
    if len(labels) != len(set(labels)):
        message = f"two {what} share a label"
        raise DomainError(message)


@dataclass(frozen=True, slots=True)
class StopInputs:
    """The inputs of the coach positions at one call, each with its provenance or unknown."""

    formations: Sourced[tuple[Alternative[Formation], ...]]
    stopping_positions: Sourced[tuple[Alternative[StoppingPosition], ...]]
    platform: Sourced[PlatformAxis]

    def __post_init__(self) -> None:
        """Known alternatives are not empty and have distinct labels."""
        _require_alternatives(self.formations, "formations")
        _require_alternatives(self.stopping_positions, "stopping positions")


class StopInputRepository(Protocol):
    """Reads the inputs of the coach positions at a call."""

    async def stop_inputs(self, run: TrainRun, call: Call) -> StopInputs:
        """The formations, stopping positions and platform axis of ``run`` at ``call``."""
        ...


class UncoveredStopInputs:
    """The inputs RailSpot holds today: none, for every call (ADR-0010)."""

    async def stop_inputs(self, run: TrainRun, call: Call) -> StopInputs:  # noqa: ARG002 # Same answer for every call.
        """Three unknowns, each with the reason it is not covered."""
        return StopInputs(
            formations=FORMATIONS_NOT_COVERED,
            stopping_positions=STOPPING_POSITIONS_NOT_COVERED,
            platform=PLATFORM_AXIS_NOT_COVERED,
        )


@dataclass(frozen=True, slots=True)
class CoachPositionsAtCall:
    """A run at the requested stop, and where its coaches will be."""

    run: TrainRun
    call: Call
    positions: Sourced[Placement]


@dataclass(frozen=True, slots=True)
class CoachPositionsAnswer:
    """The coach positions of the runs of a number at a stop, with coverage and attributions."""

    number: str
    service_date: date
    stop_id: str
    results: tuple[CoachPositionsAtCall, ...]
    timetables: tuple[Timetable, ...]
    attributions: tuple[Attribution, ...]


def _validity(provenances: Sequence[Provenance]) -> tuple[datetime | None, datetime | None]:
    """The period in which every provenance is valid: the latest start and the earliest end."""
    starts = [p.valid_from for p in provenances if p.valid_from is not None]
    ends = [p.valid_until for p in provenances if p.valid_until is not None]
    return (max(starts) if starts else None, min(ends) if ends else None)


class CoachPositionQueries:
    """Computes the coach positions of train runs at a stop."""

    def __init__(
        self,
        timetable: TimetableQueries,
        inputs: StopInputRepository,
        sources: SourceRepository,
        clock: Callable[[], datetime],
    ) -> None:
        """Read through the given use case and repositories; ``clock`` returns the UTC time."""
        self._timetable = timetable
        self._inputs = inputs
        self._sources = sources
        self._clock = clock

    async def coach_positions(
        self, number: str, service_date: date, stop_id: str
    ) -> CoachPositionsAnswer:
        """The coach positions of every run of ``number`` on ``service_date`` at ``stop_id``.

        A run that calls at the stop twice has two results; runs that do not call there have none.

        Raises:
            DomainError: if ``number`` is not a valid train number.
        """
        runs = await self._timetable.train_runs(number, service_date)
        policy = await self._sources.display_policy()
        cited = {run.provenance.source for run in runs.runs}
        results: list[CoachPositionsAtCall] = []
        for run in runs.runs:
            for call in run.calls:
                if call.stop_id != stop_id:
                    continue
                inputs = await self._inputs.stop_inputs(run, call)
                formations = policy.show(inputs.formations)
                stops = policy.show(inputs.stopping_positions)
                platform = policy.show(inputs.platform)
                positions = self._positions(formations, stops, platform)
                if isinstance(positions, Known):
                    cited |= sources_of(formations, stops, platform)
                results.append(CoachPositionsAtCall(run=run, call=call, positions=positions))
        return CoachPositionsAnswer(
            number=runs.number,
            service_date=service_date,
            stop_id=stop_id,
            results=tuple(results),
            timetables=runs.timetables,
            attributions=tuple(await self._sources.attributions(cited)),
        )

    def _positions(
        self,
        formations: Sourced[tuple[Alternative[Formation], ...]],
        stops: Sourced[tuple[Alternative[StoppingPosition], ...]],
        platform: Sourced[PlatformAxis],
    ) -> Sourced[Placement]:
        """The placement of every combination of the alternatives, or why it cannot be made."""
        if not (
            isinstance(formations, Known)
            and isinstance(stops, Known)
            and isinstance(platform, Known)
        ):
            reasons = " ".join(
                value.reason
                for value in (formations, stops, platform)
                if isinstance(value, Unknown)
            )
            return Unknown(f"{NEEDS} {reasons}")
        inputs = (formations.provenance, stops.provenance, platform.provenance)
        valid_from, valid_until = _validity(inputs)
        if valid_from is not None and valid_until is not None and valid_from >= valid_until:
            return Unknown(NOT_VALID_TOGETHER)
        hypotheses = [
            Hypothesis(f"{formation.label}; {stop.label}", formation.value, stop.value)
            for formation in formations.value
            for stop in stops.value
        ]
        sources = ", ".join(sorted({provenance.source for provenance in inputs}))
        return Known(
            predict(hypotheses, platform.value),
            Provenance(
                source=ENGINE_SOURCE,
                retrieved_at=self._clock(),
                status=Status.INFERRED,
                valid_from=valid_from,
                valid_until=valid_until,
                note=f"Computed from the formation, stopping position and platform of {sources}.",
            ),
        )
