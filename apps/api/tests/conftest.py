"""Shared fixtures for the RailSpot API test suite."""

import logging
import os
lazy from collections.abc import Iterator

import hypothesis
import pytest
from fastapi.testclient import TestClient

from railspot_api.main import create_app
from railspot_api.settings import Settings


@pytest.fixture(autouse=True)
def _isolate_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep ``RAILSPOT_*`` variables of the developer's shell out of every test."""
    for name in list(os.environ):
        if name.startswith("RAILSPOT_"):
            monkeypatch.delenv(name)


@pytest.fixture
def restore_logging() -> Iterator[None]:
    """Snapshot the process-wide logging configuration and restore it after the test."""
    loggers = [
        logging.getLogger(name) for name in ("", "uvicorn", "uvicorn.error", "uvicorn.access")
    ]
    snapshot = [
        (logger, logger.level, list(logger.handlers), logger.propagate) for logger in loggers
    ]
    yield
    for logger, level, handlers, propagate in snapshot:
        logger.setLevel(level)
        logger.handlers[:] = handlers
        logger.propagate = propagate


@pytest.fixture
def settings() -> Settings:
    """Deterministic settings for an application under test."""
    return Settings(environment="test", log_level="INFO", release_version="1.2.3")


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    """HTTP client bound to an application built from :func:`settings`."""
    with TestClient(create_app(settings)) as test_client:
        yield test_client


# Property-based tests: no per-example deadline (shared CI runners are slow and noisy), and a
# reproduction blob printed on failure.
hypothesis.settings.register_profile("railspot", deadline=None, print_blob=True)
hypothesis.settings.load_profile("railspot")
