# syntax=docker/dockerfile:1
# RailSpot API image. Dependencies are installed from uv.lock in a build stage; the runtime stage
# only contains the virtual environment and runs as an unprivileged user.
# Build from the repository root: docker build --file infra/docker/api.Dockerfile .

FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f AS uv

FROM python:3.15.2-slim-trixie@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /src
# Dependencies first: source changes do not invalidate this layer.
COPY pyproject.toml uv.lock .python-version ./
COPY apps/api/pyproject.toml apps/api/pyproject.toml
# Every workspace member manifest is needed to resolve the workspace; only the API is installed.
COPY tools/pyproject.toml tools/pyproject.toml
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-workspace --package railspot-api
COPY apps/api apps/api
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable --package railspot-api

FROM python:3.15.2-slim-trixie@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS runtime
ARG RAILSPOT_RELEASE_VERSION=unreleased
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RAILSPOT_ENVIRONMENT=production \
    RAILSPOT_RELEASE_VERSION=${RAILSPOT_RELEASE_VERSION}
RUN groupadd --system --gid 10001 railspot \
    && useradd --system --uid 10001 --gid railspot --no-create-home --shell /usr/sbin/nologin railspot
COPY --from=build /opt/venv /opt/venv
# The reviewed reference data travel with the code that reads them: `railspot-api import-reference`
# (run from /app, its default data root) loads exactly the files of this release.
WORKDIR /app
COPY data/reference data/reference
USER railspot:railspot
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
# The HTTP access log stays disabled: it would record client IP addresses (personal data).
CMD ["uvicorn", "railspot_api.main:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
