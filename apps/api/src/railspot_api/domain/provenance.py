"""Provenance and sourced values, the domain form of ``data/schemas/provenance.schema.json``.

Every railway value RailSpot holds is either :class:`Known` — the value with its
:class:`Provenance` — or :class:`Unknown` with the reason it is missing. There is no third form,
so no value can appear without its source, its timing and its status (ADR-0009).
"""

import math
from dataclasses import dataclass
from enum import StrEnum
lazy from datetime import datetime

from railspot_api.domain.checks import require_https_url, require_slug, require_text, require_utc
from railspot_api.domain.errors import DomainError


class Status(StrEnum):
    """How the source came to state the value."""

    SCHEDULED = "scheduled"
    """Planned by the operator."""
    OBSERVED = "observed"
    """Measured or published as a fact by the source."""
    INFERRED = "inferred"
    """Computed by RailSpot."""
    REPORTED = "reported"
    """Stated by a person and not independently verified."""


class Validation(StrEnum):
    """How far the value has been checked against other evidence."""

    UNVERIFIED = "unverified"
    """A single source states it."""
    CORROBORATED = "corroborated"
    """An independent source agrees."""
    CONFLICTING = "conflicting"
    """An independent source disagrees; the provenance note explains how."""
    VERIFIED = "verified"
    """An authoritative source or an on-site survey confirms it."""


class Unit(StrEnum):
    """SI units an uncertainty range can be expressed in."""

    METRE = "m"
    SECOND = "s"
    DEGREE = "deg"


@dataclass(frozen=True, slots=True)
class UncertaintyRange:
    """Interval that contains the true value, as stated by the source or a validated model."""

    lower: float
    upper: float
    unit: Unit

    def __post_init__(self) -> None:
        """Reject non-finite bounds and inverted intervals."""
        if not (math.isfinite(self.lower) and math.isfinite(self.upper)):
            message = "uncertainty bounds must be finite numbers"
            raise DomainError(message)
        if self.lower > self.upper:
            message = f"uncertainty lower bound {self.lower} exceeds the upper bound {self.upper}"
            raise DomainError(message)


@dataclass(frozen=True, slots=True)
class UnknownUncertainty:
    """The source says the uncertainty of the value is unknown."""


type Uncertainty = UncertaintyRange | UnknownUncertainty


@dataclass(frozen=True, slots=True, kw_only=True)
class Provenance:
    """Origin, timing and status of one value.

    Instants are normalised to UTC. ``valid_from`` and ``valid_until`` bound the period in which
    the source says the value holds; outside it the value is stale and must not be presented as
    current.
    """

    source: str
    retrieved_at: datetime
    status: Status
    observed_at: datetime | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    evidence: str | None = None
    validation: Validation | None = None
    uncertainty: Uncertainty | None = None
    note: str | None = None

    def __post_init__(self) -> None:
        """Validate the fields and normalise every instant to UTC."""
        require_slug(self.source, "provenance source")
        object.__setattr__(self, "retrieved_at", require_utc(self.retrieved_at, "retrieved_at"))
        for name in ("observed_at", "valid_from", "valid_until"):
            instant: datetime | None = getattr(self, name)
            if instant is not None:
                object.__setattr__(self, name, require_utc(instant, name))
        if (
            self.valid_from is not None
            and self.valid_until is not None
            and self.valid_from >= self.valid_until
        ):
            message = "valid_from must be earlier than valid_until"
            raise DomainError(message)
        if self.evidence is not None:
            require_https_url(self.evidence, "evidence")
        if self.note is not None:
            require_text(self.note, "provenance note")
        if self.validation is Validation.CONFLICTING and self.note is None:
            message = "a conflicting value needs a note that explains the conflict"
            raise DomainError(message)

    def is_valid_at(self, instant: datetime) -> bool:
        """Whether ``instant`` falls inside the validity period stated by the source."""
        moment = require_utc(instant, "instant")
        starts = self.valid_from is None or self.valid_from <= moment
        ends = self.valid_until is None or moment < self.valid_until
        return starts and ends


@dataclass(frozen=True, slots=True)
class Known[T]:
    """A value together with its provenance."""

    value: T
    provenance: Provenance

    def __post_init__(self) -> None:
        """A known value is never ``None``: missing values are :class:`Unknown`."""
        if self.value is None:
            message = "a known value cannot be None; use Unknown with a reason"
            raise DomainError(message)


@dataclass(frozen=True, slots=True)
class Unknown:
    """A value RailSpot does not have, and why."""

    reason: str

    def __post_init__(self) -> None:
        """The reason is mandatory: an unexplained gap is a defect."""
        require_text(self.reason, "unknown reason")


type Sourced[T] = Known[T] | Unknown


def sources_of(*values: Known[object] | Unknown) -> frozenset[str]:
    """Return the ids of the sources behind the known values among ``values``."""
    return frozenset(value.provenance.source for value in values if isinstance(value, Known))
