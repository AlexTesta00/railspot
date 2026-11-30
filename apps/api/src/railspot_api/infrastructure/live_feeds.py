"""Read live feeds over HTTPS under the provider contract (§3) and decode them.

Requests
    HTTPS only, to the host of the configured feed URL: a redirect is followed, at most
    :data:`MAX_REDIRECTS` times, only to that host over HTTPS, and any other is refused. Each read
    has connection, read and overall time limits. Bodies over the size limit are refused, and so
    are compressed bodies (RailSpot asks for ``Accept-Encoding: identity``), so that a small answer
    cannot expand without bound. The user agent names RailSpot and its project page, never a
    person; the proxy and certificate settings of the environment are not used.

Answers
    200 gives the body; 401 and 403 are a refusal of access; 429 asks RailSpot to slow down, and
    its ``Retry-After`` is kept (also on 503); other 5xx statuses and failed connections make the
    source unavailable; any other status is out of contract.
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from http import HTTPStatus
lazy from collections.abc import Callable

import httpx2

from railspot_api.application.live import FailureKind, LiveSourceError
from railspot_api.infrastructure.gtfs_realtime import MAX_FEED_BYTES, decode_feed
lazy from railspot_api.domain.live import LiveFeed

USER_AGENT = "RailSpot/{version} (+https://github.com/AlexTesta00/railspot)"
MAX_REDIRECTS = 3
MAX_RETRY_AFTER = timedelta(days=1)
"""Longest wait a source can ask for; longer requests are cut to it."""
_UNAUTHORIZED = frozenset({HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN})
_NO_WAIT = timedelta(0)


@dataclass(frozen=True, slots=True, kw_only=True)
class FetchLimits:
    """Time limits, in seconds, and the size limit, in bytes, of one read."""

    connect_s: float = 5.0
    read_s: float = 10.0
    total_s: float = 30.0
    max_bytes: int = MAX_FEED_BYTES


def feed_client(*, version: str, limits: FetchLimits) -> httpx2.AsyncClient:
    """The HTTP client of the live feeds: it follows no redirect and ignores the environment."""
    return httpx2.AsyncClient(
        follow_redirects=False,
        trust_env=False,
        timeout=httpx2.Timeout(limits.read_s, connect=limits.connect_s),
        headers={"User-Agent": USER_AGENT.format(version=version), "Accept-Encoding": "identity"},
    )


class FeedFetcher:
    """Fetches the body of one feed URL (module documentation)."""

    def __init__(
        self,
        url: str,
        *,
        client: httpx2.AsyncClient,
        limits: FetchLimits,
        clock: Callable[[], datetime],
    ) -> None:
        """Fetch ``url`` through ``client``.

        Raises:
            ValueError: if ``url`` is not an absolute HTTPS URL.
        """
        self._url = httpx2.URL(url)
        if self._url.scheme != "https" or not self._url.host:
            message = f"a live feed is read over HTTPS from a named host, not {url!r}"
            raise ValueError(message)
        self._client = client
        self._limits = limits
        self._clock = clock

    async def fetch(self) -> bytes:
        """The body of the feed.

        Raises:
            LiveSourceError: if the source cannot be read under the contract.
        """
        try:
            async with asyncio.timeout(self._limits.total_s):
                return await self._follow()
        except TimeoutError as error:
            message = f"no complete answer within {self._limits.total_s:g} s"
            raise LiveSourceError(FailureKind.UNAVAILABLE, message) from error
        except httpx2.HTTPError as error:
            message = f"the request failed ({type(error).__name__})"
            raise LiveSourceError(FailureKind.UNAVAILABLE, message) from error

    async def _follow(self) -> bytes:
        url = self._url
        for _ in range(MAX_REDIRECTS + 1):
            async with self._client.stream("GET", url) as response:
                if not response.is_redirect:
                    return await self._body(response)
                url = self._target(response)
        message = f"more than {MAX_REDIRECTS} redirects"
        raise LiveSourceError(FailureKind.OUT_OF_CONTRACT, message)

    def _target(self, response: httpx2.Response) -> httpx2.URL:
        """Where a redirect leads, if it stays on the feed's host over HTTPS."""
        try:
            target = response.url.join(response.headers["Location"])
        except httpx2.InvalidURL as error:
            message = "a redirect gives an invalid location"
            raise LiveSourceError(FailureKind.OUT_OF_CONTRACT, message) from error
        if target.scheme != "https" or target.host != self._url.host:
            message = f"a redirect to {target.scheme}://{target.host} is refused"
            raise LiveSourceError(FailureKind.OUT_OF_CONTRACT, message)
        return target

    async def _body(self, response: httpx2.Response) -> bytes:
        status = response.status_code
        if status != HTTPStatus.OK:
            raise self._failure(response)
        encoding = response.headers.get("Content-Encoding", "identity").strip().lower()
        if encoding != "identity":
            message = f"a compressed answer ({encoding}) is refused"
            raise LiveSourceError(FailureKind.OUT_OF_CONTRACT, message)
        declared = response.headers.get("Content-Length", "0").strip()
        if not declared.isdigit() or int(declared) > self._limits.max_bytes:
            message = f"the answer declares {declared!r} bytes"
            raise LiveSourceError(FailureKind.OUT_OF_CONTRACT, message)
        body = bytearray()
        async for chunk in response.aiter_bytes():
            body += chunk
            if len(body) > self._limits.max_bytes:
                message = f"the answer exceeds {self._limits.max_bytes} bytes"
                raise LiveSourceError(FailureKind.OUT_OF_CONTRACT, message)
        return bytes(body)

    def _failure(self, response: httpx2.Response) -> LiveSourceError:
        status = response.status_code
        wait = retry_after(response.headers.get("Retry-After"), self._clock())
        if status in _UNAUTHORIZED:
            return LiveSourceError(FailureKind.UNAUTHORIZED, f"status {status}")
        if status == HTTPStatus.TOO_MANY_REQUESTS:
            return LiveSourceError(FailureKind.RATE_LIMITED, f"status {status}", retry_after=wait)
        if status >= HTTPStatus.INTERNAL_SERVER_ERROR:
            return LiveSourceError(FailureKind.UNAVAILABLE, f"status {status}", retry_after=wait)
        return LiveSourceError(FailureKind.OUT_OF_CONTRACT, f"status {status}")


def retry_after(value: str | None, now: datetime) -> timedelta | None:
    """The wait a ``Retry-After`` header asks for (RFC 9110 §10.2.3), at most a day.

    Seconds or an HTTP date are understood; anything else is ignored.
    """
    if value is None:
        return None
    text = value.strip()
    if text.isdigit():
        return timedelta(seconds=min(int(text), int(MAX_RETRY_AFTER.total_seconds())))
    try:
        moment = parsedate_to_datetime(text)
    except TypeError, ValueError:
        return None
    if moment.tzinfo is None:
        return None
    return min(max(moment - now, _NO_WAIT), MAX_RETRY_AFTER)


class GtfsRealtimeReader:
    """Reads a GTFS-Realtime feed: fetched under the provider contract, then decoded."""

    def __init__(self, fetcher: FeedFetcher, *, clock: Callable[[], datetime]) -> None:
        """Read through ``fetcher``, stamping each feed with the time it was received."""
        self._fetcher = fetcher
        self._clock = clock

    async def read(self) -> LiveFeed:
        """The current feed.

        Raises:
            LiveSourceError: if it cannot be fetched or decoded.
        """
        payload = await self._fetcher.fetch()
        return decode_feed(payload, received_at=self._clock())
