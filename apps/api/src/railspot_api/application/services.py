"""The use cases the HTTP layer serves, assembled by the composition root."""

from dataclasses import dataclass

lazy from railspot_api.application.catalogue import Catalogue
lazy from railspot_api.application.coach_positions import CoachPositionQueries
lazy from railspot_api.application.connections import ConnectionQueries
lazy from railspot_api.application.live import LiveData
lazy from railspot_api.application.observations import ObservationRetention, Observations
lazy from railspot_api.application.rolling_stock import RollingStockCatalogue
lazy from railspot_api.application.station_layout import StationLayouts
lazy from railspot_api.application.timetable import TimetableQueries


@dataclass(frozen=True, slots=True)
class Services:
    """Use cases of one application instance."""

    catalogue: Catalogue
    timetable: TimetableQueries
    rolling_stock: RollingStockCatalogue
    coach_positions: CoachPositionQueries
    station_layouts: StationLayouts
    connections: ConnectionQueries
    live: LiveData
    observations: Observations
    retention: ObservationRetention
