"""Errors as RFC 9457 problem details (``application/problem+json``)."""

import math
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
        "description": "The query cannot be answered as asked; the type says why when it can",
    }
}
RATE_LIMITED: Responses = {
    HTTPStatus.TOO_MANY_REQUESTS.value: {
        "model": Problem,
        "description": (
            "Too many requests from this client, or too many reports where they are accepted; "
            "the type says which; retry after the Retry-After delay"
        ),
    }
}
TOO_MANY_REQUESTS = "urn:railspot:problem:too-many-requests"
TOO_MANY_REPORTS = "urn:railspot:problem:too-many-reports"


class RateLimitedError(Exception):
    """A client went beyond one of its limits."""

    def __init__(self, retry_after_s: float, *, problem_type: str, what: str) -> None:
        """Keep how long the client must wait, and the type of the limit it reached.

        ``what`` names the things the client sent too many of, such as ``"reports"``.
        """
        super().__init__(f"too many {what}; retry after {math.ceil(retry_after_s)} s")
        self.retry_after_s = retry_after_s
        self.problem_type = problem_type


def problem(
    status: HTTPStatus,
    detail: str,
    headers: dict[str, str] | None = None,
    problem_type: str = "about:blank",
) -> JSONResponse:
    """A problem-details response."""
    body = Problem(type=problem_type, title=status.phrase, status=status.value, detail=detail)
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
        problem_type = error.problem_type if isinstance(error, InvalidQueryError) else "about:blank"
        return problem(HTTPStatus.UNPROCESSABLE_CONTENT, str(error), problem_type=problem_type)

    async def rate_limited(_: Request, error: Exception) -> JSONResponse:
        # Starlette types handlers for any exception; this one is registered for RateLimitedError.
        wait = error.retry_after_s if isinstance(error, RateLimitedError) else 60.0
        problem_type = (
            error.problem_type if isinstance(error, RateLimitedError) else TOO_MANY_REQUESTS
        )
        return problem(
            HTTPStatus.TOO_MANY_REQUESTS,
            str(error),
            headers={"Retry-After": str(math.ceil(wait))},
            problem_type=problem_type,
        )

    app.add_exception_handler(NotFoundError, not_found)
    app.add_exception_handler(UnavailableError, unavailable)
    app.add_exception_handler(InvalidQueryError, invalid)
    app.add_exception_handler(RateLimitedError, rate_limited)
