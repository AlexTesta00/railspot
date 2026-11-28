"""Errors as RFC 9457 problem details (``application/problem+json``)."""

from http import HTTPStatus
from typing import Any

from fastapi.responses import JSONResponse
lazy from fastapi import FastAPI, Request

from railspot_api.application.errors import InvalidQueryError, NotFoundError, UnavailableError
from railspot_api.http.schemas import Problem

PROBLEM_JSON = "application/problem+json"
RETRY_AFTER_SECONDS = 30
type Responses = dict[int | str, dict[str, Any]]

NOT_FOUND: Responses = {HTTPStatus.NOT_FOUND.value: {"model": Problem, "description": "Not found"}}
UNAVAILABLE: Responses = {
    HTTPStatus.SERVICE_UNAVAILABLE.value: {
        "model": Problem,
        "description": "The database is unavailable",
    }
}
INVALID: Responses = {
    HTTPStatus.UNPROCESSABLE_CONTENT.value: {
        "model": Problem,
        "description": "The query cannot be answered as asked",
    }
}


def problem(status: HTTPStatus, detail: str, headers: dict[str, str] | None = None) -> JSONResponse:
    """A problem-details response."""
    body = Problem(title=status.phrase, status=status.value, detail=detail)
    return JSONResponse(
        body.model_dump(), status_code=status.value, media_type=PROBLEM_JSON, headers=headers
    )


def install_error_handlers(app: FastAPI) -> None:
    """Render the application errors as problem details."""

    async def not_found(_: Request, error: Exception) -> JSONResponse:
        return problem(HTTPStatus.NOT_FOUND, str(error))

    async def unavailable(_: Request, error: Exception) -> JSONResponse:
        return problem(
            HTTPStatus.SERVICE_UNAVAILABLE,
            str(error),
            headers={"Retry-After": str(RETRY_AFTER_SECONDS)},
        )

    async def invalid(_: Request, error: Exception) -> JSONResponse:
        return problem(HTTPStatus.UNPROCESSABLE_CONTENT, str(error))

    app.add_exception_handler(NotFoundError, not_found)
    app.add_exception_handler(UnavailableError, unavailable)
    app.add_exception_handler(InvalidQueryError, invalid)
