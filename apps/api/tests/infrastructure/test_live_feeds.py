"""Reading live feeds over an in-memory HTTP transport: no request leaves the process."""

import asyncio
from datetime import UTC, datetime, timedelta
lazy from collections.abc import AsyncIterator, Callable, Coroutine

import httpx2
import pytest

from gtfs_rt_testing import CREATED_AT, TripUpdate, trip_updates
from railspot_api.application.live import FailureKind, LiveSourceError
from railspot_api.infrastructure.live_feeds import (
    MAX_REDIRECTS,
    FeedFetcher,
    FetchLimits,
    GtfsRealtimeReader,
    feed_client,
    retry_after,
)

pytestmark = pytest.mark.anyio

URL = "https://feeds.example.test/trip-updates"
NOW = datetime(2026, 12, 1, 7, 30, tzinfo=UTC)
LIMITS = FetchLimits(max_bytes=64)

type Handler = (
    Callable[[httpx2.Request], httpx2.Response]
    | Callable[[httpx2.Request], Coroutine[None, None, httpx2.Response]]
)


def _fetcher(handler: Handler, limits: FetchLimits = LIMITS) -> FeedFetcher:
    client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler), follow_redirects=False)
    return FeedFetcher(URL, client=client, limits=limits, clock=lambda: NOW)


async def _failure(handler: Handler, limits: FetchLimits = LIMITS) -> LiveSourceError:
    with pytest.raises(LiveSourceError) as caught:
        await _fetcher(handler, limits).fetch()
    return caught.value


async def test_the_body_of_the_feed_is_returned() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, content=b"feed")

    assert await _fetcher(handler).fetch() == b"feed"
    assert [(r.method, str(r.url)) for r in requests] == [("GET", URL)]


async def test_redirects_are_followed_on_the_same_host_only() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/trip-updates":
            return httpx2.Response(302, headers={"Location": "/v2/trip-updates"})
        return httpx2.Response(200, content=b"moved")

    assert await _fetcher(handler).fetch() == b"moved"


@pytest.mark.parametrize(
    ("location", "detail"),
    [
        ("https://elsewhere.example.test/feed", "redirect to https://elsewhere.example.test"),
        ("http://feeds.example.test/feed", "redirect to http://feeds.example.test"),
        ("https://feeds.example\x00.test/", "invalid location"),
    ],
    ids=["host", "scheme", "invalid"],
)
async def test_redirects_off_the_host_are_refused(location: str, detail: str) -> None:
    failure = await _failure(lambda _: httpx2.Response(301, headers={"Location": location}))

    assert failure.kind is FailureKind.OUT_OF_CONTRACT
    assert detail in failure.detail


async def test_endless_redirects_are_refused() -> None:
    hops: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        hops.append(request.url.path)
        return httpx2.Response(307, headers={"Location": f"/hop{len(hops)}"})

    failure = await _failure(handler)

    assert failure.kind is FailureKind.OUT_OF_CONTRACT
    assert len(hops) == MAX_REDIRECTS + 1


@pytest.mark.parametrize(
    ("status", "headers", "kind", "wait"),
    [
        (401, {}, FailureKind.UNAUTHORIZED, None),
        (403, {}, FailureKind.UNAUTHORIZED, None),
        (429, {"Retry-After": "120"}, FailureKind.RATE_LIMITED, timedelta(minutes=2)),
        (
            503,
            {"Retry-After": "Tue, 01 Dec 2026 07:35:00 GMT"},
            FailureKind.UNAVAILABLE,
            timedelta(minutes=5),
        ),
        (500, {}, FailureKind.UNAVAILABLE, None),
        (404, {}, FailureKind.OUT_OF_CONTRACT, None),
        (204, {}, FailureKind.OUT_OF_CONTRACT, None),
    ],
)
async def test_statuses_map_to_typed_failures(
    status: int, headers: dict[str, str], kind: FailureKind, wait: timedelta | None
) -> None:
    failure = await _failure(lambda _: httpx2.Response(status, headers=headers))

    assert (failure.kind, failure.retry_after) == (kind, wait)
    assert failure.detail == f"status {status}"


@pytest.mark.parametrize(
    ("response", "detail"),
    [
        (httpx2.Response(200, content=b"x", headers={"Content-Encoding": "gzip"}), "compressed"),
        (httpx2.Response(200, headers={"Content-Length": "65"}), "declares '65' bytes"),
        (httpx2.Response(200, headers={"Content-Length": "many"}), "declares 'many' bytes"),
    ],
    ids=["compressed", "declared-size", "declared-nonsense"],
)
async def test_oversized_and_compressed_answers_are_refused(
    response: httpx2.Response, detail: str
) -> None:
    failure = await _failure(lambda _: response)

    assert failure.kind is FailureKind.OUT_OF_CONTRACT
    assert detail in failure.detail


async def test_a_body_larger_than_the_limit_is_cut_off() -> None:
    async def chunks() -> AsyncIterator[bytes]:
        yield b"a" * 40
        yield b"b" * 40

    failure = await _failure(lambda _: httpx2.Response(200, content=chunks()))

    assert failure.kind is FailureKind.OUT_OF_CONTRACT
    assert "exceeds 64 bytes" in failure.detail


@pytest.mark.parametrize(
    "error",
    [httpx2.ConnectError("refused"), httpx2.ReadTimeout("slow")],
    ids=["connect", "timeout"],
)
async def test_transport_failures_make_the_source_unavailable(error: Exception) -> None:
    def handler(_: httpx2.Request) -> httpx2.Response:
        raise error

    failure = await _failure(handler)

    assert failure.kind is FailureKind.UNAVAILABLE
    assert type(error).__name__ in failure.detail


async def test_a_read_has_an_overall_time_limit() -> None:
    async def handler(_: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(1)
        return httpx2.Response(200)

    failure = await _failure(handler, FetchLimits(total_s=0.01))

    assert failure.kind is FailureKind.UNAVAILABLE
    assert "within 0.01 s" in failure.detail


async def test_only_https_feeds_on_a_named_host_can_be_read() -> None:
    async with httpx2.AsyncClient() as client:
        for url in ("http://feeds.example.test/feed", "https:///feed"):
            with pytest.raises(ValueError, match="over HTTPS"):
                FeedFetcher(url, client=client, limits=LIMITS, clock=lambda: NOW)


@pytest.mark.parametrize(
    ("value", "wait"),
    [
        (None, None),
        ("30", timedelta(seconds=30)),
        ("99999999999", timedelta(days=1)),
        ("Tue, 01 Dec 2026 07:31:00 GMT", timedelta(minutes=1)),
        ("Tue, 01 Dec 2026 07:00:00 GMT", timedelta(0)),
        ("Sat, 01 Dec 2029 07:00:00 GMT", timedelta(days=1)),
        ("Tue, 01 Dec 2026 07:31:00", None),
        ("soon", None),
    ],
)
def test_the_wait_a_source_asks_for_is_read(value: str | None, wait: timedelta | None) -> None:
    assert retry_after(value, NOW) == wait


async def test_a_gtfs_realtime_feed_is_fetched_and_decoded() -> None:
    payload = trip_updates(TripUpdate())
    fetcher = _fetcher(
        lambda _: httpx2.Response(200, content=payload), FetchLimits(max_bytes=len(payload))
    )
    reader = GtfsRealtimeReader(fetcher, clock=lambda: CREATED_AT + timedelta(seconds=3))

    feed = await reader.read()

    assert feed.created_at == CREATED_AT
    assert [update.trip_id for update in feed.updates] == ["SYN-1"]


async def test_the_client_identifies_railspot_and_ignores_the_environment() -> None:
    client = feed_client(version="1.2.3", limits=FetchLimits())
    try:
        assert client.headers["User-Agent"] == (
            "RailSpot/1.2.3 (+https://github.com/AlexTesta00/railspot)"
        )
        assert client.headers["Accept-Encoding"] == "identity"
        assert not client.follow_redirects
        assert not client.trust_env
    finally:
        await client.aclose()
