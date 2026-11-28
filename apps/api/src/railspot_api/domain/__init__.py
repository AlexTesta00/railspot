"""Railway domain of RailSpot: immutable values and pure functions.

Nothing here imports FastAPI, Pydantic, SQLAlchemy, a database driver or an HTTP client (the
import contracts in ``pyproject.toml`` enforce it), so the domain is tested without a database,
a frontend or network access. Units are SI; instants are timezone-aware and normalised to UTC.
"""
