"""The data source registry, the domain form of ``data/schemas/data-source.schema.json``."""

from dataclasses import dataclass
from enum import StrEnum
lazy from datetime import date

from railspot_api.domain.checks import require_https_url, require_slug, require_text
from railspot_api.domain.errors import DomainError


class Access(StrEnum):
    """How a source can be reached."""

    PUBLIC_WEB_PAGE = "public-web-page"
    DOCUMENTED_PUBLIC_API = "documented-public-api"
    OPEN_DATA_DOWNLOAD = "open-data-download"
    PUBLIC_DOWNLOAD = "public-download"
    REGISTRATION_DOWNLOAD = "registration-download"
    PARTNER_API = "partner-api"
    INTERNAL = "internal"
    NOT_AVAILABLE = "not-available"


class CommercialReuse(StrEnum):
    """Whether the source's terms allow commercial reuse."""

    ALLOWED = "allowed"
    ALLOWED_WITH_CONDITIONS = "allowed-with-conditions"
    NOT_ALLOWED = "not-allowed"
    UNCLEAR = "unclear"
    NOT_APPLICABLE = "not-applicable"


class Authorization(StrEnum):
    """RailSpot's legal basis for using the source."""

    NOT_REQUIRED = "not-required"
    """The published licence suffices."""
    REQUIRED_NOT_OBTAINED = "required-not-obtained"
    OBTAINED = "obtained"
    """A written authorization is on file."""
    NOT_APPLICABLE = "not-applicable"
    """Internal sources."""


class Need(StrEnum):
    """RailSpot needs a source can serve."""

    TIMETABLE = "timetable"
    REALTIME = "realtime"
    PLATFORM_ASSIGNMENT = "platform-assignment"
    FORMATION = "formation"
    PLATFORM_GEOMETRY = "platform-geometry"
    STATION_NAVIGATION = "station-navigation"
    STATION_IDENTITY = "station-identity"
    ROLLING_STOCK = "rolling-stock"


USABLE_AUTHORIZATIONS = frozenset({Authorization.NOT_REQUIRED, Authorization.OBTAINED})


@dataclass(frozen=True, slots=True)
class Licence:
    """The licence a source publishes its data under."""

    name: str
    spdx: str | None
    url: str | None

    def __post_init__(self) -> None:
        """Validate the licence name and URL."""
        require_text(self.name, "licence name")
        if self.spdx is not None:
            require_text(self.spdx, "SPDX identifier")
        if self.url is not None:
            require_https_url(self.url, "licence URL")


@dataclass(frozen=True, slots=True, kw_only=True)
class DataSource:
    """One entry of the source registry.

    ``enabled`` is the switch that lets importers and adapters read the source; it can only be on
    when the authorization is ``not-required`` or ``obtained`` (ADR-0009, provider contract).
    ``attribution`` is the text RailSpot must show with the source's data when its licence
    requires one.
    """

    id: str
    name: str
    owner: str
    urls: tuple[str, ...]
    access: Access
    formats: tuple[str, ...]
    update_frequency: str
    coverage: str
    authentication: str
    rate_limits: str
    licence: Licence
    attribution: str | None
    commercial_reuse: CommercialReuse
    commercial_reuse_basis: str
    retention: str
    authorization: Authorization
    enabled: bool
    needs: frozenset[Need]
    study: str
    open_questions: tuple[str, ...]

    def __post_init__(self) -> None:
        """Validate the entry and the rule that only authorized sources can be enabled."""
        require_slug(self.id, "source id")
        for name in (
            "name",
            "owner",
            "update_frequency",
            "coverage",
            "authentication",
            "rate_limits",
            "commercial_reuse_basis",
            "retention",
            "study",
        ):
            require_text(getattr(self, name), f"{name} of source {self.id!r}")
        for url in self.urls:
            require_https_url(url, f"URL of source {self.id!r}")
        if self.attribution is not None:
            require_text(self.attribution, f"attribution of source {self.id!r}")
        if self.enabled and self.authorization not in USABLE_AUTHORIZATIONS:
            message = (
                f"source {self.id!r} cannot be enabled with authorization "
                f"{self.authorization.value!r}"
            )
            raise DomainError(message)


@dataclass(frozen=True, slots=True)
class SourceRegistry:
    """The reviewed registry: every source RailSpot has studied."""

    reviewed_on: date
    sources: tuple[DataSource, ...]

    def __post_init__(self) -> None:
        """Ids are unique."""
        seen: set[str] = set()
        for source in self.sources:
            if source.id in seen:
                message = f"duplicate source id {source.id!r}"
                raise DomainError(message)
            seen.add(source.id)

    def get(self, source_id: str) -> DataSource | None:
        """Return the source with ``source_id``, if registered."""
        return next((source for source in self.sources if source.id == source_id), None)
