"""Passenger observations.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-30

Anonymous reports of passengers (D-0058 to D-0061), kept apart from the reference, timetable and
OpenStreetMap data: no column can hold anything about the person. ``kept_until`` is twelve calendar
months after the minute a report arrived; reports are deleted once it has passed. The run is named
by the timetable and trip it was resolved to, without a foreign key, so that replacing a timetable
never deletes reports.
"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the table of passenger observations."""
    op.execute("""
        CREATE TABLE passenger_observations (
            id uuid PRIMARY KEY,
            kind text NOT NULL CHECK (kind IN ('platform', 'coach-position')),
            station_id text NOT NULL,
            timetable text NOT NULL,
            trip_id text NOT NULL,
            service_date date NOT NULL,
            train_number text NOT NULL,
            track text NOT NULL,
            train_part text CHECK (train_part IN ('front', 'coach')),
            coach_number smallint CHECK (coach_number BETWEEN 1 AND 99),
            sector text CHECK (sector ~ '^[A-Z]$'),
            received_at timestamptz NOT NULL
                CHECK (date_trunc('minute', received_at) = received_at),
            kept_until timestamptz NOT NULL CHECK (kept_until > received_at),
            notice text NOT NULL,
            CONSTRAINT passenger_observations_kind_matches_position
                CHECK ((kind = 'platform') = (train_part IS NULL AND sector IS NULL)),
            CONSTRAINT passenger_observations_position_is_complete
                CHECK ((train_part IS NULL) = (sector IS NULL)),
            CONSTRAINT passenger_observations_coach_has_number
                CHECK ((train_part = 'coach') IS TRUE = (coach_number IS NOT NULL))
        )
    """)
    op.execute(
        "CREATE INDEX passenger_observations_kept_until_idx ON passenger_observations (kept_until)"
    )
    op.execute(
        "CREATE INDEX passenger_observations_station_idx "
        "ON passenger_observations (station_id, service_date)"
    )


def downgrade() -> None:
    """Drop the table of passenger observations."""
    op.execute("DROP TABLE passenger_observations")
