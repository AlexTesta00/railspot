"""Writes the OpenStreetMap station layer of the database (D-0041)."""

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from railspot_api.infrastructure.layout_codec import layout_to_json
from railspot_api.infrastructure.schema import osm_station_layouts
lazy from railspot_api.domain.station_layout import StationLayout


class OsmLayerStore:
    """Replaces the layout of a station with one derived from a newer extract."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Write through ``engine``."""
        self._engine = engine

    async def replace(self, layout: StationLayout) -> None:
        """Store ``layout`` as the layout of its station, in one transaction."""
        statement = insert(osm_station_layouts).values(
            station_id=layout.station,
            retrieved_at=layout.provenance.retrieved_at,
            observed_at=layout.provenance.observed_at,
            layout=layout_to_json(layout),
        )
        statement = statement.on_conflict_do_update(
            index_elements=[osm_station_layouts.c.station_id],
            set_={
                "retrieved_at": statement.excluded.retrieved_at,
                "observed_at": statement.excluded.observed_at,
                "layout": statement.excluded.layout,
                "imported_at": func.now(),
            },
        )
        async with self._engine.begin() as connection:
            await connection.execute(statement)
