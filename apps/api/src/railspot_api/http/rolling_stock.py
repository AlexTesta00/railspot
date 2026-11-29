"""The rolling-stock catalogue."""

from typing import Annotated

from fastapi import APIRouter, Path

from railspot_api.http.errors import NOT_FOUND, UNAVAILABLE
from railspot_api.http.schemas import (
    AttributionModel,
    RollingStockDetail,
    RollingStockList,
    UnitTypeModel,
)
from railspot_api.http.stations import STATION_ID
lazy from railspot_api.application.rolling_stock import RollingStockCatalogue


def build_rolling_stock_router(catalogue: RollingStockCatalogue) -> APIRouter:
    """Create the rolling-stock resources."""
    router = APIRouter(prefix="/api/v1", tags=["rolling stock"])

    @router.get("/rolling-stock", summary="The rolling-stock catalogue", responses=UNAVAILABLE)
    async def list_rolling_stock() -> RollingStockList:
        """Every type, with what is known of its geometry and why the rest is not."""
        types, attributions = await catalogue.list_types()
        return RollingStockList(
            types=[UnitTypeModel.of(unit_type) for unit_type in types],
            attributions=[AttributionModel.of(attribution) for attribution in attributions],
        )

    @router.get(
        "/rolling-stock/{type_id}",
        summary="One rolling-stock type",
        responses=NOT_FOUND | UNAVAILABLE,
    )
    async def get_rolling_stock_type(
        type_id: Annotated[str, Path(pattern=STATION_ID, max_length=64)],
    ) -> RollingStockDetail:
        """A type of the catalogue, with the provenance of every value."""
        unit_type, attributions = await catalogue.unit_type(type_id)
        return RollingStockDetail(
            type=UnitTypeModel.of(unit_type),
            attributions=[AttributionModel.of(attribution) for attribution in attributions],
        )

    return router
