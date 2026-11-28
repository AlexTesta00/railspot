"""Station search, station detail and the coverage register."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from railspot_api.application.catalogue import MAX_RADIUS_M, MAX_RESULTS, StationQuery
from railspot_api.application.errors import InvalidQueryError
from railspot_api.domain.geo import GeoPoint
from railspot_api.http.errors import INVALID, NOT_FOUND, UNAVAILABLE
from railspot_api.http.schemas import (
    AttributionModel,
    CoverageModel,
    StationDetail,
    StationList,
    StationModel,
)
lazy from railspot_api.application.catalogue import Catalogue

STATION_ID = r"^[a-z0-9]+(-[a-z0-9]+)*$"


def build_station_router(catalogue: Catalogue) -> APIRouter:
    """Create the station and coverage resources."""
    router = APIRouter(prefix="/api/v1", tags=["stations"])

    @router.get(
        "/stations", summary="Search stations by name or position", responses=INVALID | UNAVAILABLE
    )
    async def search_stations(
        q: Annotated[
            str | None,
            Query(max_length=100, description="Part of the name; case and accents are ignored."),
        ] = None,
        lat: Annotated[float | None, Query(ge=-90, le=90, description="Latitude (WGS 84).")] = None,
        lon: Annotated[
            float | None, Query(ge=-180, le=180, description="Longitude (WGS 84).")
        ] = None,
        radius_m: Annotated[
            float, Query(gt=0, le=MAX_RADIUS_M, description="Search radius around lat/lon, in m.")
        ] = 5_000.0,
        limit: Annotated[int, Query(ge=1, le=MAX_RESULTS)] = 10,
    ) -> StationList:
        """Stations whose name contains ``q`` and within ``radius_m`` of the position."""
        if lat is None or lon is None:
            if lat is not None or lon is not None:
                message = "give both lat and lon, or neither"
                raise InvalidQueryError(message)
            near = None
        else:
            near = GeoPoint(lat=lat, lon=lon)
        matches, attributions = await catalogue.search(
            StationQuery(text=q, near=near, radius_m=radius_m, limit=limit)
        )
        return StationList.of(matches, attributions)

    @router.get("/stations/{station_id}", summary="One station", responses=NOT_FOUND | UNAVAILABLE)
    async def get_station(
        station_id: Annotated[str, Path(pattern=STATION_ID, max_length=64)],
    ) -> StationDetail:
        """A station of the catalogue, with the provenance of every value."""
        station, attributions = await catalogue.station(station_id)
        return StationDetail(
            station=StationModel.of(station),
            attributions=[AttributionModel.of(attribution) for attribution in attributions],
        )

    @router.get("/coverage", summary="The coverage register", responses=NOT_FOUND | UNAVAILABLE)
    async def get_coverage(
        station: Annotated[str | None, Query(pattern=STATION_ID, max_length=64)] = None,
    ) -> CoverageModel:
        """What RailSpot can and cannot tell, per station and per data dimension."""
        return CoverageModel.of(await catalogue.coverage(station))

    return router
