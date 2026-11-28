"""Reference data and timetable schema.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-29

Every sourced attribute is three columns: the value, its provenance (``jsonb``) and the reason it
is unknown; a check constraint allows only a value with its provenance, or a reason (ADR-0011).
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SLUG = r"^[a-z0-9]+(-[a-z0-9]+)*$"
HTTPS_URL = r"^https://\S+$"
MAX_SERVICE_SECONDS = 7 * 86_400 - 1


def _sourced(column: str, sql_type: str) -> str:
    """Columns and constraint of one sourced attribute."""
    return f"""
        {column} {sql_type},
        {column}_provenance jsonb CHECK (jsonb_typeof({column}_provenance) = 'object'
            AND {column}_provenance ? 'source'),
        {column}_unknown_reason text CHECK ({column}_unknown_reason ~ '\\S'),
        CONSTRAINT stations_{column}_is_sourced CHECK (
            ({column} IS NOT NULL AND {column}_provenance IS NOT NULL
                AND {column}_unknown_reason IS NULL)
            OR ({column} IS NULL AND {column}_provenance IS NULL
                AND {column}_unknown_reason IS NOT NULL)
        ),"""


def upgrade() -> None:
    """Create the reference and timetable tables."""
    op.execute(f"""
        CREATE TABLE data_sources (
            id text PRIMARY KEY CHECK (id ~ '{SLUG}'),
            name text NOT NULL,
            licence_name text NOT NULL,
            licence_spdx text,
            licence_url text CHECK (licence_url ~ '{HTTPS_URL}'),
            attribution text,
            commercial_reuse text NOT NULL CHECK (commercial_reuse IN (
                'allowed', 'allowed-with-conditions', 'not-allowed', 'unclear', 'not-applicable')),
            authorization_status text NOT NULL CHECK (authorization_status IN (
                'not-required', 'required-not-obtained', 'obtained', 'not-applicable')),
            enabled boolean NOT NULL,
            reviewed_on date NOT NULL,
            entry jsonb NOT NULL CHECK (jsonb_typeof(entry) = 'object'),
            CONSTRAINT data_sources_enabled_needs_authorization CHECK (
                NOT enabled OR authorization_status IN ('not-required', 'obtained'))
        )
    """)
    op.execute(f"""
        CREATE TABLE stations (
            id text PRIMARY KEY CHECK (id ~ '{SLUG}'),
            pilot boolean NOT NULL,
            {_sourced("name", "text")}
            search_key text,
            {_sourced("location", "geography(Point, 4326)")}
            {_sourced("osm_id", "text CHECK (osm_id ~ '^(node|way|relation)/[0-9]+$')")}
            {_sourced("uic_code", "text CHECK (uic_code ~ '^83[0-9]{5}$')")}
            {_sourced("rinf_id", "text")}
            CONSTRAINT stations_search_key_follows_name CHECK (
                (name IS NULL) = (search_key IS NULL))
        )
    """)
    op.execute("CREATE INDEX stations_location_idx ON stations USING gist (location)")
    op.execute("""
        CREATE TABLE coverage_entries (
            station_id text NOT NULL REFERENCES stations (id) ON DELETE CASCADE,
            dimension text NOT NULL CHECK (dimension IN ('timetable', 'realtime',
                'platform-assignment', 'formation', 'platform-geometry', 'station-navigation')),
            status text NOT NULL CHECK (status IN (
                'none', 'candidate', 'authorized', 'integrated', 'validated')),
            note text NOT NULL,
            as_of date NOT NULL,
            PRIMARY KEY (station_id, dimension)
        )
    """)
    op.execute("""
        CREATE TABLE coverage_entry_sources (
            station_id text NOT NULL,
            dimension text NOT NULL,
            source_id text NOT NULL REFERENCES data_sources (id),
            position smallint NOT NULL CHECK (position >= 0),
            PRIMARY KEY (station_id, dimension, source_id),
            UNIQUE (station_id, dimension, position),
            FOREIGN KEY (station_id, dimension)
                REFERENCES coverage_entries (station_id, dimension) ON DELETE CASCADE
        )
    """)
    op.execute(r"""
        CREATE TABLE timetable_feeds (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            source_id text NOT NULL UNIQUE REFERENCES data_sources (id),
            sha256 text NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
            retrieved_at timestamptz NOT NULL,
            imported_at timestamptz NOT NULL DEFAULT now(),
            first_service_date date NOT NULL,
            last_service_date date NOT NULL,
            CONSTRAINT timetable_feeds_period_is_ordered CHECK (
                first_service_date <= last_service_date)
        )
    """)
    op.execute("""
        CREATE TABLE timetable_agencies (
            feed_id bigint NOT NULL REFERENCES timetable_feeds (id) ON DELETE CASCADE,
            agency_id text NOT NULL,
            name text NOT NULL,
            timezone text NOT NULL,
            PRIMARY KEY (feed_id, agency_id)
        )
    """)
    op.execute("""
        CREATE TABLE timetable_stops (
            feed_id bigint NOT NULL REFERENCES timetable_feeds (id) ON DELETE CASCADE,
            stop_id text NOT NULL,
            name text NOT NULL,
            location geography(Point, 4326),
            PRIMARY KEY (feed_id, stop_id)
        )
    """)
    op.execute("""
        CREATE TABLE timetable_routes (
            feed_id bigint NOT NULL,
            route_id text NOT NULL,
            agency_id text NOT NULL,
            short_name text,
            long_name text,
            mode text NOT NULL CHECK (mode IN ('rail', 'bus', 'other')),
            PRIMARY KEY (feed_id, route_id),
            FOREIGN KEY (feed_id, agency_id)
                REFERENCES timetable_agencies (feed_id, agency_id) ON DELETE CASCADE
        )
    """)
    op.execute("""
        CREATE TABLE timetable_trips (
            feed_id bigint NOT NULL,
            trip_id text NOT NULL,
            route_id text NOT NULL,
            service_id text NOT NULL,
            published_number text NOT NULL,
            headsign text,
            PRIMARY KEY (feed_id, trip_id),
            FOREIGN KEY (feed_id, route_id)
                REFERENCES timetable_routes (feed_id, route_id) ON DELETE CASCADE
        )
    """)
    # A train that changes number on the way has several public numbers.
    op.execute("""
        CREATE TABLE timetable_trip_numbers (
            feed_id bigint NOT NULL,
            trip_id text NOT NULL,
            number text NOT NULL CHECK (number ~ '^[0-9A-Z]{1,10}$'),
            PRIMARY KEY (feed_id, trip_id, number),
            FOREIGN KEY (feed_id, trip_id)
                REFERENCES timetable_trips (feed_id, trip_id) ON DELETE CASCADE
        )
    """)
    op.execute(
        "CREATE INDEX timetable_trip_numbers_number_idx ON timetable_trip_numbers (number, feed_id)"
    )
    op.execute("""
        CREATE TABLE timetable_service_dates (
            feed_id bigint NOT NULL REFERENCES timetable_feeds (id) ON DELETE CASCADE,
            service_id text NOT NULL,
            service_date date NOT NULL,
            PRIMARY KEY (feed_id, service_id, service_date)
        )
    """)
    op.execute(f"""
        CREATE TABLE timetable_stop_times (
            feed_id bigint NOT NULL,
            trip_id text NOT NULL,
            stop_sequence integer NOT NULL CHECK (stop_sequence >= 0),
            stop_id text NOT NULL,
            arrival_seconds integer CHECK (arrival_seconds BETWEEN 0 AND {MAX_SERVICE_SECONDS}),
            departure_seconds integer CHECK (
                departure_seconds BETWEEN 0 AND {MAX_SERVICE_SECONDS}),
            PRIMARY KEY (feed_id, trip_id, stop_sequence),
            FOREIGN KEY (feed_id, trip_id)
                REFERENCES timetable_trips (feed_id, trip_id) ON DELETE CASCADE,
            FOREIGN KEY (feed_id, stop_id)
                REFERENCES timetable_stops (feed_id, stop_id) ON DELETE CASCADE,
            CONSTRAINT timetable_stop_times_departure_follows_arrival CHECK (
                departure_seconds >= arrival_seconds)
        )
    """)


def downgrade() -> None:
    """Drop the reference and timetable tables, dependants first."""
    for table in (
        "timetable_stop_times",
        "timetable_service_dates",
        "timetable_trip_numbers",
        "timetable_trips",
        "timetable_routes",
        "timetable_stops",
        "timetable_agencies",
        "timetable_feeds",
        "coverage_entry_sources",
        "coverage_entries",
        "stations",
        "data_sources",
    ):
        op.execute(f"DROP TABLE {table}")
