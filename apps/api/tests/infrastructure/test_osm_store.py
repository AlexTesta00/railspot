import math
from datetime import UTC, datetime
from pathlib import Path

import pytest
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from railspot_api.domain.geo import GeoPoint, LocalPlane
from railspot_api.infrastructure.osm import read_osm
from railspot_api.infrastructure.osm_store import OsmLayerStore
from railspot_api.infrastructure.reference_files import read_reference_data
from railspot_api.infrastructure.reference_store import ReferenceStore
from railspot_api.infrastructure.repositories import SqlStationLayoutRepository
from station_testing import ORIGIN, SHORTEST_1_TO_3_M, write_station

pytestmark = pytest.mark.anyio
REPOSITORY_DATA = Path(__file__).resolve().parents[4] / "data"


async def test_a_layout_is_stored_and_replaced(
    database_engine: AsyncEngine, tmp_path: Path
) -> None:
    await ReferenceStore(database_engine).replace(read_reference_data(REPOSITORY_DATA))
    first = read_osm(
        write_station(tmp_path), "rimini", ORIGIN, datetime(2026, 11, 29, 10, tzinfo=UTC)
    )
    later = read_osm(
        write_station(tmp_path), "rimini", ORIGIN, datetime(2026, 11, 30, 10, tzinfo=UTC)
    )
    store, repository = OsmLayerStore(database_engine), SqlStationLayoutRepository(database_engine)

    await store.replace(first)
    stored = await repository.layout("rimini")
    await store.replace(later)
    replaced = await repository.layout("rimini")

    assert stored is not None
    assert stored.edges == first.edges
    path = stored.path("1", "3")
    assert path is not None
    assert math.isclose(path.length_m, SHORTEST_1_TO_3_M, abs_tol=1e-6)
    assert replaced is not None
    assert replaced.provenance.retrieved_at == datetime(2026, 11, 30, 10, tzinfo=UTC)
    assert await repository.layout("riccione") is None


async def test_local_distances_agree_with_postgis_geodesics(database_engine: AsyncEngine) -> None:
    """The local plane against PostGIS distances on the WGS 84 spheroid, within its bound."""
    origin = GeoPoint(45.5321653, 10.2128181)
    plane = LocalPlane(origin)
    pairs = [
        (plane.unproject(-600, -400), plane.unproject(700, 900)),
        (plane.unproject(0, 0), plane.unproject(1_400, 0)),
        (plane.unproject(0, -1_400), plane.unproject(0, 1_400)),
    ]
    async with database_engine.connect() as connection:
        for start, end in pairs:
            geodesic = (
                await connection.exec_driver_sql(
                    "SELECT ST_Distance(ST_GeogFromText($1), ST_GeogFromText($2), true)",
                    (f"POINT({start.lon!r} {start.lat!r})", f"POINT({end.lon!r} {end.lat!r})"),
                )
            ).scalar_one()
            assert abs(plane.distance_m(start, end) - geodesic) <= 5e-4 * geodesic
