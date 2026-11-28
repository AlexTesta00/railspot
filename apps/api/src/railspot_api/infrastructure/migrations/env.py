"""Alembic environment: runs the migrations over an asyncpg connection."""

import asyncio

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine
lazy from sqlalchemy.engine import Connection


def _run(connection: Connection) -> None:
    context.configure(connection=connection, transaction_per_migration=True)
    with context.begin_transaction():
        context.run_migrations()


async def _run_online(url: str) -> None:
    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(_run)
            await connection.commit()
    finally:
        await engine.dispose()


def main() -> None:
    """Run the migrations against the configured database (online mode only)."""
    if context.is_offline_mode():
        message = "offline (SQL script) migrations are not supported"
        raise RuntimeError(message)
    url = context.config.get_main_option("sqlalchemy.url")
    if url is None:
        message = "no database URL configured for the migrations"
        raise RuntimeError(message)
    asyncio.run(_run_online(url))


main()
