"""Enable PostGIS.

Revision ID: 0001
Revises: None
Create Date: 2026-11-29
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Make the PostGIS types and functions available."""
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")


def downgrade() -> None:
    """Nothing to revert: the extension may predate the schema or serve other databases."""
