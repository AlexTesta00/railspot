"""OpenStreetMap station layer.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-29

The layout of each station derived from an OpenStreetMap extract (platform edges, walkways,
lifts) is stored as one ``jsonb`` document: it is always read whole, to build the station's graph.
The table holds OpenStreetMap-derived data only, apart from RailSpot's own data (D-0041).
"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the OpenStreetMap station layer."""
    op.execute("""
        CREATE TABLE osm_station_layouts (
            station_id text PRIMARY KEY REFERENCES stations (id) ON DELETE CASCADE,
            retrieved_at timestamptz NOT NULL,
            observed_at timestamptz,
            layout jsonb NOT NULL CHECK (jsonb_typeof(layout) = 'object'),
            imported_at timestamptz NOT NULL DEFAULT now()
        )
    """)


def downgrade() -> None:
    """Drop the OpenStreetMap station layer."""
    op.execute("DROP TABLE osm_station_layouts")
