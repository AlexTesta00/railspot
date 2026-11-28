from http import HTTPStatus

lazy from fastapi.testclient import TestClient


def test_health_reports_ok_and_the_release_version(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == HTTPStatus.OK
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"status": "ok", "version": "1.2.3"}


def test_health_rejects_unsupported_methods(client: TestClient) -> None:
    response = client.post("/health")

    assert response.status_code == HTTPStatus.METHOD_NOT_ALLOWED
