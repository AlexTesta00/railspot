"""Rolling-stock catalogue.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-29

Each fact of a type is a sourced attribute: value, provenance (``jsonb``) and unknown reason, with
the same check as in revision 0002. Car-by-car geometry is stored as ``jsonb``: it is read as one
value object and never queried by its parts.
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

SLUG = r"^[a-z0-9]+(-[a-z0-9]+)*$"


def _sourced(column: str, sql_type: str) -> str:
    """Columns and constraint of one sourced attribute."""
    return f"""
        {column} {sql_type},
        {column}_provenance jsonb CHECK (jsonb_typeof({column}_provenance) = 'object'
            AND {column}_provenance ? 'source'),
        {column}_unknown_reason text CHECK ({column}_unknown_reason ~ '\\S'),
        CONSTRAINT rolling_stock_types_{column}_is_sourced CHECK (
            ({column} IS NOT NULL AND {column}_provenance IS NOT NULL
                AND {column}_unknown_reason IS NULL)
            OR ({column} IS NULL AND {column}_provenance IS NULL
                AND {column}_unknown_reason IS NOT NULL)
        )"""


def upgrade() -> None:
    """Create the rolling-stock catalogue."""
    columns = ",".join(
        (
            _sourced("name", "text"),
            _sourced("length_m", "double precision CHECK (length_m > 0 AND length_m <= 1000)"),
            _sourced("car_count", "integer CHECK (car_count >= 1)"),
            _sourced("cars", "jsonb CHECK (jsonb_typeof(cars) = 'object')"),
            _sourced("wikidata_id", "text CHECK (wikidata_id ~ '^Q[1-9][0-9]*$')"),
        )
    )
    op.execute(f"""
        CREATE TABLE rolling_stock_types (
            id text PRIMARY KEY CHECK (id ~ '{SLUG}'),
            {columns}
        )
    """)


def downgrade() -> None:
    """Drop the rolling-stock catalogue."""
    op.execute("DROP TABLE rolling_stock_types")
