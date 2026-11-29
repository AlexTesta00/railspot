"""Write the reference data into the database, replacing what was there in one transaction."""

from dataclasses import dataclass
lazy from collections.abc import Callable

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
lazy from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from railspot_api.domain.provenance import Known, Sourced, Unknown
from railspot_api.infrastructure.json_codec import geometry_to_json, provenance_to_json
from railspot_api.infrastructure.schema import (
    coverage_entries,
    coverage_entry_sources,
    data_sources,
    rolling_stock_types,
    stations,
)
lazy from railspot_api.domain.rolling_stock import UnitType
lazy from railspot_api.domain.sources import DataSource
lazy from railspot_api.domain.stations import Station
lazy from railspot_api.infrastructure.reference_files import ReferenceData


class ReferenceStoreError(RuntimeError):
    """The database refused the reference data; nothing was changed."""


@dataclass(frozen=True, slots=True)
class ReferenceSummary:
    """What an import wrote."""

    sources: int
    stations: int
    coverage_entries: int
    rolling_stock_types: int


def _source_entry(source: DataSource) -> dict[str, object]:
    """The registry entry as reviewed, in the shape of ``data-source.schema.json``."""
    licence = source.licence
    return {
        "id": source.id,
        "name": source.name,
        "owner": source.owner,
        "urls": list(source.urls),
        "access": source.access.value,
        "formats": list(source.formats),
        "update_frequency": source.update_frequency,
        "coverage": source.coverage,
        "authentication": source.authentication,
        "rate_limits": source.rate_limits,
        "licence": {"name": licence.name, "spdx": licence.spdx, "url": licence.url},
        "attribution": source.attribution,
        "commercial_reuse": source.commercial_reuse.value,
        "commercial_reuse_basis": source.commercial_reuse_basis,
        "retention": source.retention,
        "authorization": source.authorization.value,
        "enabled": source.enabled,
        "needs": sorted(need.value for need in source.needs),
        "study": source.study,
        "open_questions": list(source.open_questions),
    }


def _sourced_columns[T](
    name: str, value: Sourced[T], encode: Callable[[T], object] | None = None
) -> dict[str, object]:
    """The value, provenance and unknown-reason columns of one sourced attribute."""
    match value:
        case Known(value=known, provenance=provenance):
            return {
                name: known if encode is None else encode(known),
                f"{name}_provenance": provenance_to_json(provenance),
                f"{name}_unknown_reason": None,
            }
        case Unknown(reason=reason):
            return {name: None, f"{name}_provenance": None, f"{name}_unknown_reason": reason}


def _unit_type_row(unit_type: UnitType) -> dict[str, object]:
    return {
        "id": unit_type.id,
        **_sourced_columns("name", unit_type.name),
        **_sourced_columns("length_m", unit_type.length),
        **_sourced_columns("car_count", unit_type.car_count),
        **_sourced_columns("cars", unit_type.cars, geometry_to_json),
        **_sourced_columns("wikidata_id", unit_type.wikidata),
    }


def _station_row(station: Station) -> dict[str, object]:
    identifiers = station.identifiers
    return {
        "id": station.id,
        "pilot": station.pilot,
        "search_key": station.search_key,
        **_sourced_columns("name", station.name),
        **_sourced_columns("location", station.location),
        **_sourced_columns("osm_id", identifiers.osm),
        **_sourced_columns("uic_code", identifiers.uic),
        **_sourced_columns("rinf_id", identifiers.rinf),
    }


class ReferenceStore:
    """Replaces the source registry, the station catalogue and the coverage register."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Write through ``engine``."""
        self._engine = engine

    async def replace(self, data: ReferenceData) -> ReferenceSummary:
        """Make the database hold exactly ``data``, or change nothing.

        Raises:
            ReferenceStoreError: if the database refuses the change, for example because a source
                that would be removed still has an imported timetable.
        """
        try:
            async with self._engine.begin() as connection:
                await connection.execute(delete(coverage_entries))
                await self._replace_sources(connection, data)
                await self._replace_stations(connection, data)
                await self._insert_coverage(connection, data)
                await self._replace_rolling_stock(connection, data)
        except IntegrityError as error:
            message = f"the database refused the reference data: {error.orig}"
            raise ReferenceStoreError(message) from error
        return ReferenceSummary(
            sources=len(data.registry.sources),
            stations=len(data.stations),
            coverage_entries=len(data.coverage.entries),
            rolling_stock_types=len(data.rolling_stock),
        )

    @staticmethod
    async def _replace_sources(connection: AsyncConnection, data: ReferenceData) -> None:
        rows = [
            {
                "id": source.id,
                "name": source.name,
                "licence_name": source.licence.name,
                "licence_spdx": source.licence.spdx,
                "licence_url": source.licence.url,
                "attribution": source.attribution,
                "commercial_reuse": source.commercial_reuse.value,
                "authorization_status": source.authorization.value,
                "enabled": source.enabled,
                "reviewed_on": data.registry.reviewed_on,
                "entry": _source_entry(source),
            }
            for source in data.registry.sources
        ]
        statement = insert(data_sources).values(rows)
        await connection.execute(
            statement.on_conflict_do_update(
                index_elements=[data_sources.c.id],
                set_={column: statement.excluded[column] for column in rows[0] if column != "id"},
            )
        )
        ids = [row["id"] for row in rows]
        await connection.execute(delete(data_sources).where(data_sources.c.id.not_in(ids)))

    @staticmethod
    async def _replace_stations(connection: AsyncConnection, data: ReferenceData) -> None:
        rows = [_station_row(station) for station in data.stations]
        if rows:
            statement = insert(stations).values(rows)
            await connection.execute(
                statement.on_conflict_do_update(
                    index_elements=[stations.c.id],
                    set_={
                        column: statement.excluded[column] for column in rows[0] if column != "id"
                    },
                )
            )
        ids = [station.id for station in data.stations]
        await connection.execute(delete(stations).where(stations.c.id.not_in(ids)))

    @staticmethod
    async def _insert_coverage(connection: AsyncConnection, data: ReferenceData) -> None:
        entries = data.coverage.entries
        if not entries:
            return
        await connection.execute(
            insert(coverage_entries),
            [
                {
                    "station_id": entry.station,
                    "dimension": entry.dimension.value,
                    "status": entry.status.value,
                    "note": entry.note,
                    "as_of": data.coverage.as_of,
                }
                for entry in entries
            ],
        )
        sources = [
            {
                "station_id": entry.station,
                "dimension": entry.dimension.value,
                "source_id": source,
                "position": position,
            }
            for entry in entries
            for position, source in enumerate(entry.sources)
        ]
        if sources:
            await connection.execute(insert(coverage_entry_sources), sources)

    @staticmethod
    async def _replace_rolling_stock(connection: AsyncConnection, data: ReferenceData) -> None:
        rows = [_unit_type_row(unit_type) for unit_type in data.rolling_stock]
        if rows:
            statement = insert(rolling_stock_types).values(rows)
            await connection.execute(
                statement.on_conflict_do_update(
                    index_elements=[rolling_stock_types.c.id],
                    set_={
                        column: statement.excluded[column] for column in rows[0] if column != "id"
                    },
                )
            )
        ids = [unit_type.id for unit_type in data.rolling_stock]
        await connection.execute(
            delete(rolling_stock_types).where(rolling_stock_types.c.id.not_in(ids))
        )
