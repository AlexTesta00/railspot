"""Response models of the ``/api/v1`` resources.

Every railway value is sourced: either a value with its provenance, or ``null`` with the reason it
is unknown (ADR-0009). Responses that contain third-party data list the attributions its licences
require.
"""

from datetime import date, datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from railspot_api.application.connections import TimeBasis
from railspot_api.application.live import Circuit, FailureKind, FeedState
from railspot_api.domain.coverage import CoverageStatus, Dimension
from railspot_api.domain.live import CallLiveState, Freshness
from railspot_api.domain.navigation import Incline, Movement, Passage
from railspot_api.domain.observations import ObservationKind
from railspot_api.domain.placement import Direction
from railspot_api.domain.platform import Reach
from railspot_api.domain.plausibility import ALLOWANCE_M, FACTOR
from railspot_api.domain.provenance import (
    Known,
    Status,
    UncertaintyRange,
    Unit,
    Unknown,
    UnknownUncertainty,
    Validation,
)
from railspot_api.domain.rolling_stock import Side
from railspot_api.domain.station_layout import EdgeOrigin
from railspot_api.domain.timetable import Mode
from railspot_api.domain.transfer import ConnectionState
from railspot_api.domain.walk_steps import StepKind
lazy from railspot_api.application.catalogue import Attribution, StationMatch
lazy from railspot_api.application.coach_positions import CoachPositionsAnswer
lazy from railspot_api.application.connections import Connection, ConnectionsAnswer, TimeUsed
lazy from railspot_api.application.live import FeedStatus, LiveCallView, LiveRunView
lazy from railspot_api.application.station_layout import PathAnswer, PlatformsAnswer, WalkingPath
lazy from railspot_api.application.timetable import Timetable, TrainRunAnswer
lazy from railspot_api.domain.coverage import CoverageRegister
lazy from railspot_api.domain.geo import GeoPoint
lazy from railspot_api.domain.intervals import Interval
lazy from railspot_api.domain.live import LiveCall, LiveEvent
lazy from railspot_api.domain.observations import Observation
lazy from railspot_api.domain.placement import Placement
lazy from railspot_api.domain.plausibility import WalkCheck
lazy from railspot_api.domain.provenance import Provenance, Sourced
lazy from railspot_api.domain.rolling_stock import UnitGeometry, UnitType
lazy from railspot_api.domain.station_layout import PlatformEdge
lazy from railspot_api.domain.stations import Station
lazy from railspot_api.domain.timetable import Call, TrainRun
lazy from railspot_api.domain.walk_steps import WalkStep


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True)


class UncertaintyModel(_Model):
    """Uncertainty of a value: unknown, or a range in SI units."""

    kind: Literal["unknown", "range"]
    lower: float | None = None
    upper: float | None = None
    unit: Unit | None = None


class ProvenanceModel(_Model):
    """Origin, timing and status of a value."""

    source: str = Field(description="Id of the source in the source registry.")
    retrieved_at: datetime = Field(description="When RailSpot obtained the value (UTC).")
    status: Status = Field(description="scheduled, observed, inferred or reported.")
    observed_at: datetime | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = Field(
        default=None, description="After this instant the value is stale."
    )
    evidence: str | None = None
    validation: Validation | None = None
    uncertainty: UncertaintyModel | None = None
    note: str | None = None

    @classmethod
    def of(cls, provenance: Provenance) -> Self:
        """Render a domain provenance."""
        uncertainty: UncertaintyModel | None = None
        match provenance.uncertainty:
            case UncertaintyRange(lower=lower, upper=upper, unit=unit):
                uncertainty = UncertaintyModel(kind="range", lower=lower, upper=upper, unit=unit)
            case UnknownUncertainty():
                uncertainty = UncertaintyModel(kind="unknown")
        return cls(
            source=provenance.source,
            retrieved_at=provenance.retrieved_at,
            status=provenance.status,
            observed_at=provenance.observed_at,
            valid_from=provenance.valid_from,
            valid_until=provenance.valid_until,
            evidence=provenance.evidence,
            validation=provenance.validation,
            uncertainty=uncertainty,
            note=provenance.note,
        )


class PointModel(_Model):
    """WGS 84 position in decimal degrees."""

    lat: float
    lon: float

    @classmethod
    def of(cls, point: GeoPoint) -> Self:
        """Render a domain point."""
        return cls(lat=point.lat, lon=point.lon)


class SourcedText(_Model):
    """A text value with its provenance, or null with the reason it is unknown."""

    value: str | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[str]) -> Self:
        """Render a sourced text."""
        match sourced:
            case Known(value=value, provenance=provenance):
                return cls(value=value, provenance=ProvenanceModel.of(provenance))
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class SourcedPoint(_Model):
    """A position with its provenance, or null with the reason it is unknown."""

    value: PointModel | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[GeoPoint]) -> Self:
        """Render a sourced position."""
        match sourced:
            case Known(value=value, provenance=provenance):
                return cls(value=PointModel.of(value), provenance=ProvenanceModel.of(provenance))
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class AttributionModel(_Model):
    """Credit required by the licence of a source whose data the response contains."""

    source: str
    text: str
    licence: str
    licence_url: str | None

    @classmethod
    def of(cls, attribution: Attribution) -> Self:
        """Render an attribution."""
        return cls(
            source=attribution.source,
            text=attribution.text,
            licence=attribution.licence,
            licence_url=attribution.licence_url,
        )


class StationIdentifiersModel(_Model):
    """External identifiers of a station."""

    osm: SourcedText = Field(description="OpenStreetMap element (type/id).")
    uic: SourcedText = Field(description="UIC station code.")
    rinf: SourcedText = Field(description="EU Register of Infrastructure operational point.")


class StationModel(_Model):
    """A station of the catalogue."""

    id: str
    pilot: bool = Field(description="Whether the station is a pilot station of the roadmap.")
    name: SourcedText
    location: SourcedPoint = Field(description="Position of the station, not of any platform.")
    identifiers: StationIdentifiersModel

    @classmethod
    def of(cls, station: Station) -> Self:
        """Render a station."""
        identifiers = station.identifiers
        return cls(
            id=station.id,
            pilot=station.pilot,
            name=SourcedText.of(station.name),
            location=SourcedPoint.of(station.location),
            identifiers=StationIdentifiersModel(
                osm=SourcedText.of(identifiers.osm),
                uic=SourcedText.of(identifiers.uic),
                rinf=SourcedText.of(identifiers.rinf),
            ),
        )


class StationMatchModel(_Model):
    """A station found by a search."""

    station: StationModel
    distance_m: float | None = Field(
        description="Great-circle distance from the searched position, in metres."
    )


class StationList(_Model):
    """Result of a station search."""

    results: list[StationMatchModel]
    attributions: list[AttributionModel]

    @classmethod
    def of(cls, matches: list[StationMatch], attributions: list[Attribution]) -> Self:
        """Render a search result."""
        return cls(
            results=[
                StationMatchModel(
                    station=StationModel.of(match.station), distance_m=match.distance_m
                )
                for match in matches
            ],
            attributions=[AttributionModel.of(attribution) for attribution in attributions],
        )


class StationDetail(_Model):
    """One station."""

    station: StationModel
    attributions: list[AttributionModel]


class CoverageEntryModel(_Model):
    """Coverage of one dimension at one station."""

    station: str
    dimension: Dimension
    status: CoverageStatus = Field(
        description="none, candidate, authorized, integrated or validated."
    )
    sources: list[str]
    note: str


class CoverageModel(_Model):
    """The coverage register: what RailSpot can and cannot tell, per station and dimension."""

    as_of: date
    entries: list[CoverageEntryModel]

    @classmethod
    def of(cls, register: CoverageRegister) -> Self:
        """Render the register."""
        return cls(
            as_of=register.as_of,
            entries=[
                CoverageEntryModel(
                    station=entry.station,
                    dimension=entry.dimension,
                    status=entry.status,
                    sources=list(entry.sources),
                    note=entry.note,
                )
                for entry in register.entries
            ],
        )


class StopModel(_Model):
    """A stop as published by the timetable."""

    id: str
    name: str
    location: PointModel | None


class CallModel(_Model):
    """A train run at one stop."""

    sequence: int
    stop: StopModel
    arrival: datetime | None = Field(description="Scheduled arrival (UTC); null at the origin.")
    departure: datetime | None = Field(
        description="Scheduled departure (UTC); null at the destination."
    )
    platform: SourcedText

    @classmethod
    def of(cls, call: Call) -> Self:
        """Render a call."""
        return cls(
            sequence=call.sequence,
            stop=StopModel(
                id=call.stop_id,
                name=call.stop_name,
                location=None if call.location is None else PointModel.of(call.location),
            ),
            arrival=call.arrival,
            departure=call.departure,
            platform=SourcedText.of(call.platform),
        )


class TrainRunSummaryModel(_Model):
    """A scheduled train run, without its calls."""

    operator: str
    numbers: list[str] = Field(description="Public numbers; several when the train changes number.")
    service_date: date
    mode: Mode
    route: str | None
    headsign: str | None
    provenance: ProvenanceModel

    @classmethod
    def of(cls, run: TrainRun) -> Self:
        """Render a run without its calls."""
        return cls(
            operator=run.operator,
            numbers=list(run.numbers),
            service_date=run.service_date,
            mode=run.mode,
            route=run.route,
            headsign=run.headsign,
            provenance=ProvenanceModel.of(run.provenance),
        )


class LiveEventModel(_Model):
    """An expected arrival or departure from live data."""

    expected: datetime = Field(description="Expected instant (UTC).")
    delay_s: int = Field(description="Expected minus scheduled, in seconds; positive when late.")
    stated: bool = Field(
        description="Stated by the source for this event; otherwise propagated from an earlier one."
    )

    @classmethod
    def of(cls, event: LiveEvent | None) -> Self | None:
        """Render an event, if any."""
        if event is None:
            return None
        return cls(expected=event.expected, delay_s=event.delay_s, stated=event.stated)


class LiveCallModel(_Model):
    """The live state of a call, matched to the scheduled call by its sequence."""

    sequence: int
    state: CallLiveState = Field(
        description="expected: live times are known; skipped: the train will not stop; "
        "no-data: the live data give no time for this call."
    )
    arrival: LiveEventModel | None
    departure: LiveEventModel | None

    @classmethod
    def of(cls, call: LiveCall) -> Self:
        """Render a live call."""
        return cls(
            sequence=call.sequence,
            state=call.state,
            arrival=LiveEventModel.of(call.arrival),
            departure=LiveEventModel.of(call.departure),
        )


class LiveRunModel(_Model):
    """What a live update says about a run."""

    freshness: Freshness = Field(
        description="fresh: usable as live; stale: shown with its age, never to be used as live."
    )
    age_s: int = Field(description="Seconds since the source measured the run's progress.")
    cancelled: bool
    calls: list[LiveCallModel] = Field(description="Empty when the run is cancelled.")


class SourcedLiveRun(_Model):
    """The live state of a run with its provenance, or null with the reason there is none."""

    value: LiveRunModel | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[LiveRunView]) -> Self:
        """Render the live state of a run."""
        match sourced:
            case Known(value=view, provenance=provenance):
                return cls(
                    value=LiveRunModel(
                        freshness=view.freshness,
                        age_s=int(view.age.total_seconds()),
                        cancelled=view.run.cancelled,
                        calls=[LiveCallModel.of(call) for call in view.run.calls],
                    ),
                    provenance=ProvenanceModel.of(provenance),
                )
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class TrainRunModel(TrainRunSummaryModel):
    """A scheduled train run, with what live data say about it."""

    calls: list[CallModel]
    live: SourcedLiveRun = Field(
        description="Live state of the run, or why there is none; the calls keep the schedule."
    )

    @classmethod
    def of_run(cls, run: TrainRun, live: Sourced[LiveRunView]) -> Self:
        """Render a run with its live state."""
        return cls(
            operator=run.operator,
            numbers=list(run.numbers),
            service_date=run.service_date,
            mode=run.mode,
            route=run.route,
            headsign=run.headsign,
            provenance=ProvenanceModel.of(run.provenance),
            calls=[CallModel.of(call) for call in run.calls],
            live=SourcedLiveRun.of(live),
        )


class TimetableModel(_Model):
    """An imported timetable and whether it covers the requested date."""

    source: str
    retrieved_at: datetime
    first_service_date: date
    last_service_date: date
    covers_service_date: bool

    @classmethod
    def of(cls, timetable: Timetable, service_date: date) -> Self:
        """Render a timetable for the requested date."""
        return cls(
            source=timetable.source,
            retrieved_at=timetable.retrieved_at,
            first_service_date=timetable.first_service_date,
            last_service_date=timetable.last_service_date,
            covers_service_date=timetable.covers(service_date),
        )


class TrainRunList(_Model):
    """Runs of a public number on a service date.

    An empty list with no timetable covering the date means the date is not covered, not that no
    such train exists.
    """

    number: str = Field(description="The number searched, in canonical form.")
    service_date: date
    runs: list[TrainRunModel]
    timetables: list[TimetableModel]
    attributions: list[AttributionModel]

    @classmethod
    def of(cls, answer: TrainRunAnswer) -> Self:
        """Render the answer."""
        return cls(
            number=answer.number,
            service_date=answer.service_date,
            runs=[
                TrainRunModel.of_run(run, live)
                for run, live in zip(answer.runs, answer.live, strict=True)
            ],
            timetables=[TimetableModel.of(t, answer.service_date) for t in answer.timetables],
            attributions=[AttributionModel.of(a) for a in answer.attributions],
        )


class Problem(_Model):
    """An error, as RFC 9457 problem details."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str


class SourcedNumber(_Model):
    """A number with its provenance, or null with the reason it is unknown."""

    value: float | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[float]) -> Self:
        """Render a sourced number."""
        match sourced:
            case Known(value=value, provenance=provenance):
                return cls(value=value, provenance=ProvenanceModel.of(provenance))
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class SourcedCount(_Model):
    """A count with its provenance, or null with the reason it is unknown."""

    value: int | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[int]) -> Self:
        """Render a sourced count."""
        match sourced:
            case Known(value=value, provenance=provenance):
                return cls(value=value, provenance=ProvenanceModel.of(provenance))
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class DoorModel(_Model):
    """A door: centre line from end A of its car, clear width and sides (seen from end A)."""

    offset_m: float
    width_m: float
    sides: list[Side]


class CarModel(_Model):
    """A car: length over couplers and doors from end A."""

    length_m: float
    doors: list[DoorModel]


class GeometryModel(_Model):
    """The cars of a unit, from end A to end B."""

    cars: list[CarModel]

    @classmethod
    def of(cls, geometry: UnitGeometry) -> Self:
        """Render a unit geometry."""
        return cls(
            cars=[
                CarModel(
                    length_m=car.length_m,
                    doors=[
                        DoorModel(
                            offset_m=door.offset_m,
                            width_m=door.width_m,
                            sides=sorted(door.sides),
                        )
                        for door in car.doors
                    ],
                )
                for car in geometry.cars
            ]
        )


class SourcedGeometry(_Model):
    """Car-by-car geometry with its provenance, or null with the reason it is unknown."""

    value: GeometryModel | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[UnitGeometry]) -> Self:
        """Render a sourced geometry."""
        match sourced:
            case Known(value=value, provenance=provenance):
                return cls(value=GeometryModel.of(value), provenance=ProvenanceModel.of(provenance))
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class UnitTypeIdentifiersModel(_Model):
    """External identifiers of a rolling-stock type."""

    wikidata: SourcedText


class UnitTypeModel(_Model):
    """A rolling-stock type: lengths in metres, positions from end A of each car."""

    id: str
    name: SourcedText
    length_m: SourcedNumber = Field(description="Overall length over couplers.")
    car_count: SourcedCount
    cars: SourcedGeometry
    identifiers: UnitTypeIdentifiersModel

    @classmethod
    def of(cls, unit_type: UnitType) -> Self:
        """Render a type."""
        return cls(
            id=unit_type.id,
            name=SourcedText.of(unit_type.name),
            length_m=SourcedNumber.of(unit_type.length),
            car_count=SourcedCount.of(unit_type.car_count),
            cars=SourcedGeometry.of(unit_type.cars),
            identifiers=UnitTypeIdentifiersModel(wikidata=SourcedText.of(unit_type.wikidata)),
        )


class RollingStockList(_Model):
    """The rolling-stock catalogue."""

    types: list[UnitTypeModel]
    attributions: list[AttributionModel]


class RollingStockDetail(_Model):
    """One rolling-stock type."""

    type: UnitTypeModel
    attributions: list[AttributionModel]


class IntervalModel(_Model):
    """A closed interval of positions along the platform, in metres from its start."""

    start_m: float
    end_m: float

    @classmethod
    def of(cls, interval: Interval) -> Self:
        """Render an interval."""
        return cls(start_m=interval.start_m, end_m=interval.end_m)

    @classmethod
    def maybe(cls, interval: Interval | None) -> Self | None:
        """Render an interval that may be empty."""
        return None if interval is None else cls.of(interval)


class SectorModel(_Model):
    """A lettered sector of the platform."""

    label: str
    span: IntervalModel


class PlatformAxisModel(_Model):
    """The platform edge: its usable length and its sectors from its start."""

    length_m: float
    sectors: list[SectorModel]


class StoppingPositionModel(_Model):
    """Where the front of the train may come to rest, and which way the train travels."""

    front: IntervalModel = Field(description="Positions the front of the train may stop at.")
    direction: Direction = Field(description="Direction of travel along the platform.")


class DoorPlacementModel(_Model):
    """A door along the platform."""

    centre: IntervalModel = Field(description="Positions the door's centre line may have.")
    width_m: float
    sides: list[Side] = Field(description="Sides it opens on, relative to the direction of travel.")
    reach: Reach = Field(
        description="Whether the door is on the platform wherever the train stops."
    )
    sectors: list[str] = Field(description="Sectors its centre line may be in.")


class CarPlacementModel(_Model):
    """A car along the platform."""

    unit_index: int
    car_index: int = Field(description="Index of the car in its unit, from end A.")
    coach_number: str | None = Field(
        description="Public coach number; null for a car without one, such as a locomotive."
    )
    possible: IntervalModel = Field(description="Every position the car may occupy.")
    certain: IntervalModel | None = Field(
        description="Positions the car occupies wherever the train stops in the range; "
        "null when there are none."
    )
    reach: Reach
    sectors: list[str] = Field(description="Sectors the car may occupy.")
    doors: list[DoorPlacementModel] = Field(description="Doors from the front of the train.")


class HypothesisPlacementModel(_Model):
    """Every car of one hypothesis (a formation with a stopping position)."""

    label: str
    stopping_position: StoppingPositionModel
    cars: list[CarPlacementModel] = Field(description="Cars from the front of the train.")


class CoachPositionsModel(_Model):
    """Where a coach may be, and certainly is, over all hypotheses; no probability is implied."""

    coach_number: str
    possible: list[IntervalModel] = Field(
        description="Positions the coach may occupy under some hypothesis, ordered and disjoint."
    )
    certain: IntervalModel | None = Field(
        description="Positions the coach occupies under every hypothesis wherever the train "
        "stops; null when there are none."
    )
    hypotheses: list[str] = Field(description="Hypotheses in which the coach is part of the train.")


class PlacementModel(_Model):
    """A train along a platform: every hypothesis, and every coach over all of them."""

    platform: PlatformAxisModel
    hypotheses: list[HypothesisPlacementModel]
    coaches: list[CoachPositionsModel]

    @classmethod
    def of(cls, placement: Placement) -> Self:
        """Render a placement."""
        return cls(
            platform=PlatformAxisModel(
                length_m=placement.platform.length_m,
                sectors=[
                    SectorModel(label=sector.label, span=IntervalModel.of(sector.span))
                    for sector in placement.platform.sectors
                ],
            ),
            hypotheses=[
                HypothesisPlacementModel(
                    label=result.label,
                    stopping_position=StoppingPositionModel(
                        front=IntervalModel.of(result.stop.front), direction=result.stop.direction
                    ),
                    cars=[
                        CarPlacementModel(
                            unit_index=car.unit_index,
                            car_index=car.car_index,
                            coach_number=car.coach_number,
                            possible=IntervalModel.of(car.possible),
                            certain=IntervalModel.maybe(car.certain),
                            reach=car.reach,
                            sectors=list(car.sectors),
                            doors=[
                                DoorPlacementModel(
                                    centre=IntervalModel.of(door.centre),
                                    width_m=door.width_m,
                                    sides=sorted(door.sides),
                                    reach=door.reach,
                                    sectors=list(door.sectors),
                                )
                                for door in car.doors
                            ],
                        )
                        for car in result.cars
                    ],
                )
                for result in placement.hypotheses
            ],
            coaches=[
                CoachPositionsModel(
                    coach_number=coach.coach_number,
                    possible=[IntervalModel.of(interval) for interval in coach.possible],
                    certain=IntervalModel.maybe(coach.certain),
                    hypotheses=list(coach.hypotheses),
                )
                for coach in placement.coaches
            ],
        )


class SourcedPlacement(_Model):
    """Coach positions computed by RailSpot with their provenance, or null with the reason."""

    value: PlacementModel | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[Placement]) -> Self:
        """Render sourced coach positions."""
        match sourced:
            case Known(value=value, provenance=provenance):
                return cls(
                    value=PlacementModel.of(value), provenance=ProvenanceModel.of(provenance)
                )
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class CoachPositionResult(_Model):
    """A run at the requested stop, and where its coaches will be."""

    run: TrainRunSummaryModel
    call: CallModel
    coach_positions: SourcedPlacement


class CoachPositionList(_Model):
    """Coach positions of the runs of a number at a stop.

    Runs that do not call at the stop have no result; the timetables tell whether an empty list
    means "no such run" or "not covered".
    """

    number: str = Field(description="The number searched, in canonical form.")
    service_date: date
    stop_id: str
    results: list[CoachPositionResult]
    timetables: list[TimetableModel]
    attributions: list[AttributionModel]

    @classmethod
    def of(cls, answer: CoachPositionsAnswer) -> Self:
        """Render the answer."""
        return cls(
            number=answer.number,
            service_date=answer.service_date,
            stop_id=answer.stop_id,
            results=[
                CoachPositionResult(
                    run=TrainRunSummaryModel.of(result.run),
                    call=CallModel.of(result.call),
                    coach_positions=SourcedPlacement.of(result.positions),
                )
                for result in answer.results
            ],
            timetables=[TimetableModel.of(t, answer.service_date) for t in answer.timetables],
            attributions=[AttributionModel.of(a) for a in answer.attributions],
        )


class SourcedSide(_Model):
    """A side with its provenance, or null with the reason it is unknown."""

    value: Side | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[Side]) -> Self:
        """Render a sourced side."""
        match sourced:
            case Known(value=value, provenance=provenance):
                return cls(value=value, provenance=ProvenanceModel.of(provenance))
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class PlatformEdgeModel(_Model):
    """The side of a platform alongside one track, as an axis from its start to its end."""

    track: str = Field(description="Public number of the track, as on the departure boards.")
    origin: EdgeOrigin = Field(description="How the axis was obtained from the map.")
    axis: list[PointModel] = Field(
        description="The axis from its start, the end from which it heads into the eastern half "
        "of the compass, to its end."
    )
    length_m: float = Field(
        description="Length of the platform as mapped, not of the stretch where doors may open."
    )
    platform_side: SourcedSide = Field(
        description="Side of the track on which the platform lies, looking along the axis."
    )
    provenance: ProvenanceModel

    @classmethod
    def of(cls, edge: PlatformEdge) -> Self:
        """Render a platform edge."""
        return cls(
            track=edge.track,
            origin=edge.origin,
            axis=[PointModel.of(point) for point in edge.axis],
            length_m=edge.length_m,
            platform_side=SourcedSide.of(edge.platform_side),
            provenance=ProvenanceModel.of(edge.provenance),
        )


class SourcedPlatformEdges(_Model):
    """The platform edges of a station with the provenance of the extract, or why there are none."""

    value: list[PlatformEdgeModel] | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None


class StationPlatforms(_Model):
    """The platform edges of a station, from its OpenStreetMap layout."""

    station_id: str
    platforms: SourcedPlatformEdges
    attributions: list[AttributionModel]

    @classmethod
    def of(cls, answer: PlatformsAnswer) -> Self:
        """Render the answer."""
        sourced = answer.platforms
        platforms = (
            SourcedPlatformEdges(
                value=[PlatformEdgeModel.of(edge) for edge in sourced.value],
                provenance=ProvenanceModel.of(sourced.provenance),
            )
            if isinstance(sourced, Known)
            else SourcedPlatformEdges(value=None, unknown_reason=sourced.reason)
        )
        return cls(
            station_id=answer.station_id,
            platforms=platforms,
            attributions=[AttributionModel.of(a) for a in answer.attributions],
        )


class WalkStepModel(_Model):
    """One step of a walk, as far as the map says (ADR-0024); no walking time is implied."""

    kind: StepKind = Field(description="What the passenger does: walk, stairs, escalator or lift.")
    length_m: float = Field(description="Length along the ground, in metres; none for a lift.")
    incline: Incline | None = Field(
        description="Stairs and escalators: up or down, or null when the map does not say."
    )
    passage: Passage | None = Field(
        description="A walk through an underpass or over an overpass, or null when neither."
    )
    tracks: list[str] = Field(
        description="A walk along a platform: the tracks it serves; empty elsewhere."
    )

    @classmethod
    def of(cls, step: WalkStep) -> Self:
        """Render a step."""
        return cls(
            kind=step.kind,
            length_m=step.length_m,
            incline=step.incline,
            passage=step.passage,
            tracks=list(step.tracks),
        )


class WalkingPathModel(_Model):
    """A walk between two platforms along the mapped walkways; no walking time is implied."""

    length_m: float = Field(description="Length along the ground, in metres.")
    stairs: int = Field(description="Stretches of stairs walked, as mapped.")
    escalators: int = Field(description="Stretches of escalators ridden, as mapped.")
    lifts: int = Field(description="Lifts taken, as mapped.")
    steps: list[WalkStepModel] = Field(
        description="The walk step by step, from the point of the origin platform nearest to it."
    )
    points: list[PointModel] = Field(description="Positions along the walk, from the origin.")

    @classmethod
    def of(cls, walk: WalkingPath) -> Self:
        """Render a walk."""
        return cls(
            length_m=walk.path.length_m,
            stairs=walk.path.count(Movement.STAIRS),
            escalators=walk.path.count(Movement.ESCALATOR),
            lifts=walk.lifts,
            steps=[WalkStepModel.of(step) for step in walk.steps],
            points=[PointModel.of(point) for point in walk.points],
        )


class SourcedWalkingPath(_Model):
    """A walk with its provenance, or null with the reason there is none."""

    value: WalkingPathModel | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None


class WalkCheckModel(_Model):
    """The walk the map gives between two platforms, against the distance between them."""

    length_m: float = Field(description="Length of the shortest walk the map gives, in metres.")
    distance_m: float = Field(
        description="Straight distance between the nearest mapped points of the two platforms, "
        "in metres."
    )
    limit_m: float = Field(
        description=f"Longest plausible walk: {FACTOR:g} times the distance plus "
        f"{ALLOWANCE_M:g} m (D-0084)."
    )
    plausible: bool = Field(
        description="Whether the walk is within the limit; an implausible walk is withheld."
    )

    @classmethod
    def of(cls, check: WalkCheck) -> Self:
        """Render a check."""
        return cls(
            length_m=check.length_m,
            distance_m=check.distance_m,
            limit_m=check.limit_m,
            plausible=check.plausible,
        )


class SourcedWalkCheck(_Model):
    """The check of a walk with its provenance, or null with the reason there is none."""

    value: WalkCheckModel | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[WalkCheck]) -> Self:
        """Render a sourced check."""
        match sourced:
            case Known(value=value, provenance=provenance):
                return cls(
                    value=WalkCheckModel.of(value), provenance=ProvenanceModel.of(provenance)
                )
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class StationPath(_Model):
    """The shortest walk between the platforms of two tracks of a station."""

    station_id: str
    from_track: str
    to_track: str
    step_free: bool = Field(description="Whether the walk avoids stairs and escalators.")
    path: SourcedWalkingPath = Field(
        description="The walk, or null with the reason: a walk the check finds implausible is "
        "withheld."
    )
    check: SourcedWalkCheck = Field(
        description="The walk the map gives against the distance between the two platforms; "
        "null when the map gives none."
    )
    attributions: list[AttributionModel]

    @classmethod
    def of(cls, answer: PathAnswer) -> Self:
        """Render the answer."""
        sourced = answer.path
        path = (
            SourcedWalkingPath(
                value=WalkingPathModel.of(sourced.value),
                provenance=ProvenanceModel.of(sourced.provenance),
            )
            if isinstance(sourced, Known)
            else SourcedWalkingPath(value=None, unknown_reason=sourced.reason)
        )
        return cls(
            station_id=answer.station_id,
            from_track=answer.origin,
            to_track=answer.destination,
            step_free=answer.step_free,
            path=path,
            check=SourcedWalkCheck.of(answer.check),
            attributions=[AttributionModel.of(a) for a in answer.attributions],
        )


CONNECTION_NOTICE = (
    "On schedule only: delays are not known, time on stairs, escalators and lifts is not "
    "included, and no connection is guaranteed."
)
LIVE_CONNECTION_NOTICE = (
    "Expected times of fresh live data where shown, the schedule elsewhere: estimates change, "
    "time on stairs, escalators and lifts is not included, and no connection is guaranteed."
)


class TimeRangeModel(_Model):
    """A range of durations, in seconds."""

    lower_s: float
    upper_s: float


class WalkAssessmentModel(_Model):
    """How the walk of a connection compares with its window."""

    distance: IntervalModel = Field(
        description="Shortest and longest plausible walk between any two platforms of the "
        "station, in m."
    )
    walking_time: TimeRangeModel = Field(description="Walking time over that distance.")
    margin: TimeRangeModel = Field(
        description="What remains of the window after the walk; below zero, it does not fit."
    )
    state: ConnectionState = Field(
        description="fits: on the times used whatever the platforms; depends: on the platforms "
        "or the pace; too-short: not even between the nearest platforms. Never a guarantee."
    )
    platform_pairs: int
    unconnected_pairs: int = Field(description="Pairs of platforms the map connects with no walk.")
    implausible_pairs: int = Field(
        description="Pairs of platforms whose walk in the map is implausible (D-0084), left out "
        "of the distance."
    )


class SourcedWalkAssessment(_Model):
    """A walk assessment with its provenance, or null with the reason."""

    value: WalkAssessmentModel | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None


class LiveCallStateModel(_Model):
    """What a live update says about one call of a run."""

    freshness: Freshness = Field(
        description="fresh: usable as live; stale: shown with its age, never to be used as live."
    )
    age_s: int = Field(description="Seconds since the source measured the run's progress.")
    cancelled: bool = Field(description="The live data cancel the whole run.")
    call: LiveCallModel | None = Field(description="Null when the run is cancelled.")


class SourcedLiveCall(_Model):
    """The live state of a call with its provenance, or null with the reason there is none."""

    value: LiveCallStateModel | None
    provenance: ProvenanceModel | None = None
    unknown_reason: str | None = None

    @classmethod
    def of(cls, sourced: Sourced[LiveCallView]) -> Self:
        """Render the live state of a call."""
        match sourced:
            case Known(value=view, provenance=provenance):
                return cls(
                    value=LiveCallStateModel(
                        freshness=view.freshness,
                        age_s=int(view.age.total_seconds()),
                        cancelled=view.cancelled,
                        call=None if view.call is None else LiveCallModel.of(view.call),
                    ),
                    provenance=ProvenanceModel.of(provenance),
                )
            case Unknown(reason=reason):
                return cls(value=None, unknown_reason=reason)


class TimeUsedModel(_Model):
    """The time of an arrival or a departure a window is measured from."""

    instant: datetime | None = Field(
        description="Null when the live data say the train does not call (cancelled or skipped)."
    )
    basis: TimeBasis = Field(
        description="scheduled, or live: the expected time of fresh live data."
    )

    @classmethod
    def of(cls, used: TimeUsed) -> Self:
        """Render a time used."""
        return cls(instant=used.instant, basis=used.basis)


class ConnectionModel(_Model):
    """A departure that follows the arrival."""

    run: TrainRunSummaryModel
    call: CallModel
    scheduled_window_s: float = Field(description="Scheduled departure minus scheduled arrival.")
    live: SourcedLiveCall = Field(description="Live state of the departure, or why there is none.")
    departure: TimeUsedModel = Field(description="The departure the window is measured to.")
    window_s: float | None = Field(
        description="Departure minus arrival on the times used; null when the departure does "
        "not take place."
    )
    assessment: SourcedWalkAssessment

    @classmethod
    def of(cls, connection: Connection) -> Self:
        """Render a connection."""
        sourced = connection.assessment
        if isinstance(sourced, Known):
            walk = sourced.value
            assessment = SourcedWalkAssessment(
                value=WalkAssessmentModel(
                    distance=IntervalModel.of(walk.distance_m),
                    walking_time=TimeRangeModel(
                        lower_s=walk.walking_time.lower_s, upper_s=walk.walking_time.upper_s
                    ),
                    margin=TimeRangeModel(lower_s=walk.margin.lower_s, upper_s=walk.margin.upper_s),
                    state=walk.state,
                    platform_pairs=walk.platform_pairs,
                    unconnected_pairs=walk.unconnected_pairs,
                    implausible_pairs=walk.implausible_pairs,
                ),
                provenance=ProvenanceModel.of(sourced.provenance),
            )
        else:
            assessment = SourcedWalkAssessment(value=None, unknown_reason=sourced.reason)
        return cls(
            run=TrainRunSummaryModel.of(connection.run),
            call=CallModel.of(connection.call),
            scheduled_window_s=connection.scheduled_window_s,
            live=SourcedLiveCall.of(connection.live),
            departure=TimeUsedModel.of(connection.departure),
            window_s=connection.window_s,
            assessment=assessment,
        )


class ArrivalConnectionsModel(_Model):
    """A run arriving at the station, and the departures that follow it."""

    run: TrainRunSummaryModel
    call: CallModel
    live: SourcedLiveCall = Field(description="Live state of the arrival, or why there is none.")
    arrival: TimeUsedModel = Field(
        description="The arrival the windows are measured from; when it does not take place, "
        "there is no connection."
    )
    connections: list[ConnectionModel]


class SpeedRangeModel(_Model):
    """The walking speeds assumed, in metres per second."""

    slow_m_s: float
    fast_m_s: float


class SourcedSpeedRange(_Model):
    """The walking speeds assumed, with their source."""

    value: SpeedRangeModel
    provenance: ProvenanceModel


class ConnectionList(_Model):
    """The connections of the runs of a number at a station."""

    number: str = Field(description="The number searched, in canonical form.")
    service_date: date
    station_id: str
    window_minutes: int
    notice: str = Field(description="What the assessments do not account for.")
    walking_speeds: SourcedSpeedRange
    arrivals: list[ArrivalConnectionsModel]
    timetables: list[TimetableModel]
    attributions: list[AttributionModel]

    @classmethod
    def of(cls, answer: ConnectionsAnswer) -> Self:
        """Render the answer."""
        return cls(
            number=answer.number,
            service_date=answer.service_date,
            station_id=answer.station_id,
            window_minutes=answer.window_minutes,
            notice=LIVE_CONNECTION_NOTICE if answer.uses_live_times else CONNECTION_NOTICE,
            walking_speeds=SourcedSpeedRange(
                value=SpeedRangeModel(
                    slow_m_s=answer.speeds.value.slow_m_s, fast_m_s=answer.speeds.value.fast_m_s
                ),
                provenance=ProvenanceModel.of(answer.speeds.provenance),
            ),
            arrivals=[
                ArrivalConnectionsModel(
                    run=TrainRunSummaryModel.of(arrival.run),
                    call=CallModel.of(arrival.call),
                    live=SourcedLiveCall.of(arrival.live),
                    arrival=TimeUsedModel.of(arrival.arrival),
                    connections=[ConnectionModel.of(c) for c in arrival.connections],
                )
                for arrival in answer.arrivals
            ],
            timetables=[TimetableModel.of(t, answer.service_date) for t in answer.timetables],
            attributions=[AttributionModel.of(a) for a in answer.attributions],
        )


class LiveFeedModel(_Model):
    """A configured live feed and what it gives now."""

    source: str = Field(description="Id of the live source in the source registry.")
    timetable: str = Field(description="Id of the timetable whose runs the feed updates.")
    state: FeedState = Field(
        description="waiting, not-enabled (the registry does not enable the source, so it is "
        "never read), registry-unavailable, available or unavailable."
    )
    created_at: datetime | None = Field(description="When the source created the kept feed.")
    retrieved_at: datetime | None = Field(description="When RailSpot received the kept feed.")
    freshness: Freshness | None
    age_s: int | None = Field(description="Seconds since the kept feed was created.")
    updates: int | None = Field(description="Run updates in the kept feed.")
    unused: int | None = Field(description="Updates of forms RailSpot does not apply.")
    rejected: int | None = Field(description="Updates refused for implausible values.")
    last_attempt_at: datetime | None
    last_failure: FailureKind | None
    consecutive_failures: int
    circuit: Circuit = Field(description="open: the source is only probed after a cool-down.")

    @classmethod
    def of(cls, status: FeedStatus) -> Self:
        """Render the status of a feed."""
        report, feed = status.report, status.report.feed
        return cls(
            source=report.config.source,
            timetable=report.config.timetable,
            state=report.state,
            created_at=None if feed is None else feed.created_at,
            retrieved_at=report.retrieved_at,
            freshness=status.freshness,
            age_s=None if status.age is None else int(status.age.total_seconds()),
            updates=None if feed is None else len(feed.updates),
            unused=None if feed is None else feed.unused,
            rejected=None if feed is None else feed.rejected,
            last_attempt_at=report.last_attempt_at,
            last_failure=report.last_failure,
            consecutive_failures=report.consecutive_failures,
            circuit=report.circuit,
        )


class LiveFeedList(_Model):
    """The configured live feeds; empty while none is configured."""

    feeds: list[LiveFeedModel]


class ObservationReportModel(BaseModel):
    """An anonymous report of a passenger at a station (D-0058, D-0060)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: ObservationKind = Field(
        description="platform: the track the train used; coach-position: where a part stopped."
    )
    station_id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=64)
    train_number: str = Field(min_length=1, max_length=12, description="Public number.")
    track: str = Field(
        min_length=1, max_length=40, description="The track as the platform signs name it."
    )
    part: Literal["front", "coach"] | None = Field(
        default=None, description="For a coach position: the front of the train, or a coach."
    )
    coach: int | None = Field(
        default=None, ge=1, le=99, description="The number the coach shows, for part coach."
    )
    sector: str | None = Field(
        default=None,
        min_length=1,
        max_length=1,
        description="For a coach position: the letter of the platform sector.",
    )
    notice: str = Field(max_length=32, description="Version of the notice the passenger read.")
    confirmed: Literal[True] = Field(
        description="The passenger confirmed the notice; reports without it are refused."
    )

    @model_validator(mode="after")
    def _position_matches_kind(self) -> Self:
        position = (self.part, self.sector)
        if self.kind is ObservationKind.PLATFORM and position != (None, None):
            message = "a platform report states no part of the train and no sector"
            raise ValueError(message)
        if self.kind is ObservationKind.COACH_POSITION and None in position:
            message = "a coach position states the part of the train and the sector"
            raise ValueError(message)
        if (self.part == "coach") != (self.coach is not None):
            message = "a coach number goes with part coach, and only with it"
            raise ValueError(message)
        return self


class RecordedObservationModel(_Model):
    """A report as RailSpot keeps it: nothing about the person."""

    id: UUID
    kind: ObservationKind
    station_id: str
    train_number: str = Field(description="The number, in canonical form.")
    service_date: date = Field(description="Service date of the run the report was matched to.")
    track: str
    received_at: datetime = Field(description="The minute the report arrived (UTC).")
    kept_until: datetime = Field(description="When the report is deleted (UTC).")

    @classmethod
    def of(cls, observation: Observation) -> Self:
        """Render a kept report."""
        return cls(
            id=observation.id,
            kind=observation.kind,
            station_id=observation.station_id,
            train_number=observation.run.number,
            service_date=observation.run.service_date,
            track=observation.track,
            received_at=observation.received_at,
            kept_until=observation.kept_until,
        )
