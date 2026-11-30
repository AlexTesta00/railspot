"""SQLAlchemy Core description of the database schema created by the migrations.

The migrations are the source of truth and are never generated from this module; a test compares
this description with a migrated database, so that the two cannot drift apart.
"""

import re
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    Double,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    MetaData,
    SmallInteger,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.types import UserDefinedType
lazy from sqlalchemy.engine import Dialect
lazy from sqlalchemy.sql.elements import BindParameter, ColumnElement

from railspot_api.domain.geo import GeoPoint

_WKT_POINT = re.compile(r"POINT\((?P<lon>\S+) (?P<lat>\S+)\)")
# Decimal digits of the WKT the database returns: more than any source publishes.
WKT_DECIMAL_DIGITS = 15


class GeographyPoint(UserDefinedType[GeoPoint]):
    """A PostGIS ``geography(Point, 4326)`` column, read and written as :class:`GeoPoint`.

    Values travel as WKT text, which keeps the driver unaware of PostGIS types: the database
    converts them with ``ST_GeogFromText`` and ``ST_AsText``.
    """

    cache_ok = True

    def get_col_spec(self, **_: Any) -> str:  # noqa: ANN401 # SQLAlchemy's signature.
        """DDL type of the column."""
        return "geography(Point,4326)"

    def bind_expression(self, bindvalue: BindParameter[GeoPoint]) -> ColumnElement[GeoPoint]:
        """Parse the WKT parameter on the database side."""
        return func.ST_GeogFromText(bindvalue, type_=self)

    def column_expression(self, colexpr: ColumnElement[GeoPoint]) -> ColumnElement[GeoPoint]:
        """Return the column as WKT."""
        return func.ST_AsText(colexpr, WKT_DECIMAL_DIGITS, type_=self)

    def bind_processor(self, dialect: Dialect) -> Any:  # noqa: ANN401 # SQLAlchemy's signature.
        """Render a point as extended WKT with its SRID."""
        del dialect

        def process(value: GeoPoint | None) -> str | None:
            return None if value is None else f"SRID=4326;POINT({value.lon!r} {value.lat!r})"

        return process

    def result_processor(self, dialect: Dialect, coltype: object) -> Any:  # noqa: ANN401 # SQLAlchemy's signature.
        """Parse the WKT the database returns."""
        del dialect, coltype

        def process(value: str | None) -> GeoPoint | None:
            if value is None:
                return None
            match = _WKT_POINT.fullmatch(value)
            if match is None:
                message = f"unexpected geography value {value!r}"
                raise ValueError(message)
            return GeoPoint(lat=float(match["lat"]), lon=float(match["lon"]))

        return process


metadata = MetaData()


# Python None must be SQL NULL, not the JSON value null: the sourced-shape checks test IS NULL.
NULLABLE_JSONB = JSONB(none_as_null=True)


def _sourced(name: str, column_type: Any) -> list[Column[Any]]:  # noqa: ANN401 # Any SQLAlchemy type.
    """The three columns of a sourced attribute."""
    return [
        Column(name, column_type),
        Column(f"{name}_provenance", NULLABLE_JSONB),
        Column(f"{name}_unknown_reason", Text),
    ]


data_sources = Table(
    "data_sources",
    metadata,
    Column("id", Text, primary_key=True),
    Column("name", Text, nullable=False),
    Column("licence_name", Text, nullable=False),
    Column("licence_spdx", Text),
    Column("licence_url", Text),
    Column("attribution", Text),
    Column("commercial_reuse", Text, nullable=False),
    Column("authorization_status", Text, nullable=False),
    Column("enabled", Boolean, nullable=False),
    Column("reviewed_on", Date, nullable=False),
    Column("entry", JSONB, nullable=False),
)

stations = Table(
    "stations",
    metadata,
    Column("id", Text, primary_key=True),
    Column("pilot", Boolean, nullable=False),
    *_sourced("name", Text),
    Column("search_key", Text),
    *_sourced("location", GeographyPoint()),
    *_sourced("osm_id", Text),
    *_sourced("uic_code", Text),
    *_sourced("rinf_id", Text),
    Index("stations_location_idx", "location", postgresql_using="gist"),
)

rolling_stock_types = Table(
    "rolling_stock_types",
    metadata,
    Column("id", Text, primary_key=True),
    *_sourced("name", Text),
    *_sourced("length_m", Double),
    *_sourced("car_count", Integer),
    *_sourced("cars", NULLABLE_JSONB),
    *_sourced("wikidata_id", Text),
)

# OpenStreetMap layer (D-0041): data derived from OpenStreetMap only, apart from RailSpot's own.
osm_station_layouts = Table(
    "osm_station_layouts",
    metadata,
    Column("station_id", Text, primary_key=True),
    Column("retrieved_at", DateTime(timezone=True), nullable=False),
    Column("observed_at", DateTime(timezone=True)),
    Column("layout", JSONB, nullable=False),
    Column("imported_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    ForeignKeyConstraint(["station_id"], ["stations.id"], ondelete="CASCADE"),
)

passenger_observations = Table(
    "passenger_observations",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("kind", Text, nullable=False),
    Column("station_id", Text, nullable=False),
    Column("timetable", Text, nullable=False),
    Column("trip_id", Text, nullable=False),
    Column("service_date", Date, nullable=False),
    Column("train_number", Text, nullable=False),
    Column("track", Text, nullable=False),
    Column("train_part", Text),
    Column("coach_number", SmallInteger),
    Column("sector", Text),
    Column("received_at", DateTime(timezone=True), nullable=False),
    Column("kept_until", DateTime(timezone=True), nullable=False),
    Column("notice", Text, nullable=False),
    Index("passenger_observations_kept_until_idx", "kept_until"),
    Index("passenger_observations_station_idx", "station_id", "service_date"),
)

coverage_entries = Table(
    "coverage_entries",
    metadata,
    Column("station_id", Text, primary_key=True),
    Column("dimension", Text, primary_key=True),
    Column("status", Text, nullable=False),
    Column("note", Text, nullable=False),
    Column("as_of", Date, nullable=False),
    ForeignKeyConstraint(["station_id"], ["stations.id"], ondelete="CASCADE"),
)

coverage_entry_sources = Table(
    "coverage_entry_sources",
    metadata,
    Column("station_id", Text, primary_key=True),
    Column("dimension", Text, primary_key=True),
    Column("source_id", Text, primary_key=True),
    Column("position", SmallInteger, nullable=False),
    ForeignKeyConstraint(["source_id"], ["data_sources.id"]),
    ForeignKeyConstraint(
        ["station_id", "dimension"],
        ["coverage_entries.station_id", "coverage_entries.dimension"],
        ondelete="CASCADE",
    ),
    UniqueConstraint("station_id", "dimension", "position"),
)

timetable_feeds = Table(
    "timetable_feeds",
    metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("source_id", Text, nullable=False, unique=True),
    Column("sha256", Text, nullable=False),
    Column("retrieved_at", DateTime(timezone=True), nullable=False),
    Column("imported_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("first_service_date", Date, nullable=False),
    Column("last_service_date", Date, nullable=False),
    ForeignKeyConstraint(["source_id"], ["data_sources.id"]),
)

timetable_agencies = Table(
    "timetable_agencies",
    metadata,
    Column("feed_id", BigInteger, primary_key=True),
    Column("agency_id", Text, primary_key=True),
    Column("name", Text, nullable=False),
    Column("timezone", Text, nullable=False),
    ForeignKeyConstraint(["feed_id"], ["timetable_feeds.id"], ondelete="CASCADE"),
)

timetable_stops = Table(
    "timetable_stops",
    metadata,
    Column("feed_id", BigInteger, primary_key=True),
    Column("stop_id", Text, primary_key=True),
    Column("name", Text, nullable=False),
    Column("location", GeographyPoint()),
    ForeignKeyConstraint(["feed_id"], ["timetable_feeds.id"], ondelete="CASCADE"),
)

timetable_routes = Table(
    "timetable_routes",
    metadata,
    Column("feed_id", BigInteger, primary_key=True),
    Column("route_id", Text, primary_key=True),
    Column("agency_id", Text, nullable=False),
    Column("short_name", Text),
    Column("long_name", Text),
    Column("mode", Text, nullable=False),
    ForeignKeyConstraint(
        ["feed_id", "agency_id"],
        ["timetable_agencies.feed_id", "timetable_agencies.agency_id"],
        ondelete="CASCADE",
    ),
)

timetable_trips = Table(
    "timetable_trips",
    metadata,
    Column("feed_id", BigInteger, primary_key=True),
    Column("trip_id", Text, primary_key=True),
    Column("route_id", Text, nullable=False),
    Column("service_id", Text, nullable=False),
    Column("published_number", Text, nullable=False),
    Column("headsign", Text),
    ForeignKeyConstraint(
        ["feed_id", "route_id"],
        ["timetable_routes.feed_id", "timetable_routes.route_id"],
        ondelete="CASCADE",
    ),
)

timetable_trip_numbers = Table(
    "timetable_trip_numbers",
    metadata,
    Column("feed_id", BigInteger, primary_key=True),
    Column("trip_id", Text, primary_key=True),
    Column("number", Text, primary_key=True),
    ForeignKeyConstraint(
        ["feed_id", "trip_id"],
        ["timetable_trips.feed_id", "timetable_trips.trip_id"],
        ondelete="CASCADE",
    ),
    Index("timetable_trip_numbers_number_idx", "number", "feed_id"),
)

timetable_service_dates = Table(
    "timetable_service_dates",
    metadata,
    Column("feed_id", BigInteger, primary_key=True),
    Column("service_id", Text, primary_key=True),
    Column("service_date", Date, primary_key=True),
    ForeignKeyConstraint(["feed_id"], ["timetable_feeds.id"], ondelete="CASCADE"),
)

timetable_stop_times = Table(
    "timetable_stop_times",
    metadata,
    Column("feed_id", BigInteger, primary_key=True),
    Column("trip_id", Text, primary_key=True),
    Column("stop_sequence", Integer, primary_key=True),
    Column("stop_id", Text, nullable=False),
    Column("arrival_seconds", Integer),
    Column("departure_seconds", Integer),
    ForeignKeyConstraint(
        ["feed_id", "trip_id"],
        ["timetable_trips.feed_id", "timetable_trips.trip_id"],
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["feed_id", "stop_id"],
        ["timetable_stops.feed_id", "timetable_stops.stop_id"],
        ondelete="CASCADE",
    ),
)
