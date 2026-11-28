from http import HTTPStatus

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from railspot_api.application.status import DependencyState
from railspot_api.http.readiness import build_readiness_router
from railspot_api.settings import Settings


def _client(state: DependencyState) -> TestClient:
    async def check() -> DependencyState:
        return state

    app = FastAPI()
    app.include_router(build_readiness_router(check=check))
    return TestClient(app)


def test_without_a_database_the_api_is_alive_but_not_ready(client: TestClient) -> None:
    assert client.get("/health").status_code == HTTPStatus.OK

    response = client.get("/ready")

    assert response.status_code == HTTPStatus.SERVICE_UNAVAILABLE
    assert response.json() == {"status": "unavailable", "database": "not-configured"}


def test_a_ready_database_makes_the_api_ready() -> None:
    response = _client(DependencyState.READY).get("/ready")

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"status": "ready", "database": "ready"}


@pytest.mark.parametrize("state", [DependencyState.UNREACHABLE, DependencyState.NOT_MIGRATED])
def test_database_problems_make_the_api_unavailable(state: DependencyState) -> None:
    response = _client(state).get("/ready")

    assert response.status_code == HTTPStatus.SERVICE_UNAVAILABLE
    assert response.json() == {"status": "unavailable", "database": state.value}


def test_database_url_must_use_the_asyncpg_driver() -> None:
    with pytest.raises(ValidationError, match="postgresql\\+asyncpg://"):
        Settings(database_url="postgresql://railspot@localhost/railspot")  # type: ignore[arg-type] # pydantic converts str to SecretStr.


def test_database_url_is_never_printed() -> None:
    settings = Settings(database_url="postgresql+asyncpg://railspot:hunter2@localhost/railspot")  # type: ignore[arg-type] # pydantic converts str to SecretStr.

    assert "hunter2" not in repr(settings)
    assert "hunter2" not in str(settings.model_dump())
