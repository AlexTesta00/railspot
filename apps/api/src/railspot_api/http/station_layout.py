"""Platforms and walking paths of the stations, from their OpenStreetMap layouts."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from railspot_api.http.errors import INVALID, NOT_FOUND, UNAVAILABLE
from railspot_api.http.schemas import StationPath, StationPlatforms
from railspot_api.http.stations import STATION_ID
lazy from railspot_api.application.station_layout import StationLayouts

TRACK_MAX_LENGTH = 16


def build_station_layout_router(layouts: StationLayouts) -> APIRouter:
    """Create the platform and path resources of the stations."""
    router = APIRouter(prefix="/api/v1", tags=["stations"])
    station = Path(pattern=STATION_ID, description="Station id in the catalogue.")
    track = Query(min_length=1, max_length=TRACK_MAX_LENGTH, description="Public track number.")

    @router.get(
        "/stations/{station_id}/platforms",
        summary="Platform edges of a station, from OpenStreetMap",
        responses=NOT_FOUND | UNAVAILABLE,
    )
    async def get_station_platforms(
        station_id: Annotated[str, station],
    ) -> StationPlatforms:
        """Each track's platform edge: its axis, its length as mapped and the side of the track."""
        return StationPlatforms.of(await layouts.platforms(station_id))

    @router.get(
        "/stations/{station_id}/paths",
        summary="Shortest walk between the platforms of two tracks",
        responses=NOT_FOUND | INVALID | UNAVAILABLE,
    )
    async def find_station_path(
        station_id: Annotated[str, station],
        from_track: Annotated[str, track],
        to_track: Annotated[str, track],
        step_free: Annotated[bool, Query(description="Avoid stairs and escalators.")] = False,  # noqa: FBT002 # A query flag.
    ) -> StationPath:
        """The shortest walk along the mapped walkways, never across tracks; no walking time."""
        return StationPath.of(
            await layouts.path(station_id, from_track, to_track, step_free=step_free)
        )

    return router
