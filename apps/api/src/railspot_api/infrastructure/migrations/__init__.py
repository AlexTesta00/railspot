"""Alembic migrations of the RailSpot database (ADR-0011).

Migrations are hand-written and reviewed; each one has a downgrade, tested against PostGIS.
The configuration is built in code, so no ``alembic.ini`` file has to be found at run time.
"""

from alembic.config import Config

SCRIPT_LOCATION = "railspot_api.infrastructure:migrations"


def alembic_config(url: str | None = None) -> Config:
    """Return the Alembic configuration, bound to the database ``url`` when given."""
    config = Config()
    config.set_main_option("script_location", SCRIPT_LOCATION)
    # Paths in the configuration are split with the operating system's separator.
    config.set_main_option("path_separator", "os")
    if url is not None:
        # Alembic stores options in a ConfigParser, which interprets "%" signs.
        config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return config
