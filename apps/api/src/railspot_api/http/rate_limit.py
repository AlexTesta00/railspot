"""Limits of requests per client, kept in memory only (D-0061, D-0067).

A client is the address a request comes from, or the ``/64`` network of an IPv6 address: a device or
a home receives a whole ``/64``, so its addresses count together. Clients are never stored, logged
or kept in clear: each one becomes an HMAC-SHA-256 under a secret drawn when the process starts, so
that the keys of this process cannot be matched with an address outside it, and they vanish with
it. Each limiter keeps a table of the clients it admitted recently, least recently admitted first:
it forgets a client once its limit is back where it started, and never holds more than
:data:`MAX_KEYS` clients, forgetting the least recently admitted beyond that; so memory stays
bounded and no request scans the table.

The limiters are not thread-safe: they run on the event loop, in asynchronous code only.
"""

import hashlib
import hmac
import ipaddress
import secrets
import time
from collections import OrderedDict, deque
from typing import Protocol
lazy from collections.abc import Awaitable, Callable

lazy from starlette.requests import Request

from railspot_api.http.errors import TOO_MANY_REQUESTS, RateLimitedError

MAX_KEYS = 100_000
"""Most clients a limiter keeps at once: memory stays bounded whatever the traffic."""

IPV6_CLIENT_PREFIX = 64
"""Prefix length of the IPv6 network that counts as one client."""

UNKNOWN_CLIENT = "unknown"
"""The client of every request whose address is unknown: such requests share one limit."""

ROUNDING_S = 1e-9
"""Rounding of floating-point instants never makes a request that is on time wait."""


def client_of(address: str) -> str:
    """The client behind an address: an IPv4 address, or the ``/64`` network of an IPv6 one.

    IPv4 addresses mapped into IPv6 count as IPv4; anything that is not an IP address, such as
    :data:`UNKNOWN_CLIENT`, is a client of its own.
    """
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if isinstance(ip, ipaddress.IPv4Address):
        return str(ip)
    if ip.ipv4_mapped is not None:
        return str(ip.ipv4_mapped)
    return str(ipaddress.IPv6Network((ip, IPV6_CLIENT_PREFIX), strict=False))


class Limiter(Protocol):
    """A limit of requests per client."""

    def wait(self, address: str) -> float:
        """Count a request from ``address``: 0 if it is admitted, else the seconds to wait."""
        ...


class ClientTable[S]:
    """The state of each client a limiter admitted recently, least recently admitted first."""

    def __init__(self, secret: bytes | None, *, idle: Callable[[S, float], bool]) -> None:
        """Key clients under ``secret``, drawn now if missing.

        ``idle`` tells whether a state is back where it started at an instant, so that forgetting
        it changes nothing; a state just admitted never is.
        """
        self._secret = secret if secret is not None else secrets.token_bytes(32)
        self._idle = idle
        self._states: OrderedDict[bytes, S] = OrderedDict()

    def key(self, address: str) -> bytes:
        """The key of the client behind ``address``."""
        return hmac.digest(self._secret, client_of(address).encode(), hashlib.sha256)

    def __len__(self) -> int:
        """How many clients are kept."""
        return len(self._states)

    def state(self, key: bytes) -> S | None:
        """The state of a client admitted recently, if it is still kept."""
        return self._states.get(key)

    def admitted(self, key: bytes, state: S, now: float) -> None:
        """Keep the state of a client just admitted; forget idle clients and any beyond the bound.

        Clients are ordered by their last admission, so the idle ones come first: each is removed
        once, and no call scans the table.
        """
        self._states[key] = state
        self._states.move_to_end(key)
        while self._states and (
            len(self._states) > MAX_KEYS or self._idle(next(iter(self._states.values())), now)
        ):
            self._states.popitem(last=False)


class WindowLimiter:
    """At most ``limit`` requests per client in any ``window_s`` seconds.

    Exact, for rare actions such as reports: each client keeps the instants of its requests admitted
    in the window. A request at ``t`` is admitted when fewer than ``limit`` admitted requests fall
    in ``(t - window_s, t]``; otherwise it waits until the oldest of them leaves the window.
    """

    def __init__(
        self,
        *,
        limit: int,
        window_s: float,
        clock: Callable[[], float] = time.monotonic,
        secret: bytes | None = None,
    ) -> None:
        """Count requests in memory, timed in seconds by a monotonic ``clock``."""
        if limit < 1 or window_s <= 0:
            message = "a rate limit needs at least one request in a positive window"
            raise ValueError(message)
        self._limit = limit
        self._window_s = window_s
        self._clock = clock
        self._clients: ClientTable[deque[float]] = ClientTable(secret, idle=self._idle)

    def wait(self, address: str) -> float:
        """Count a request from ``address``: 0 if it is admitted, else the seconds to wait."""
        now = self._clock()
        key = self._clients.key(address)
        recent = self._clients.state(key)
        if recent is None:
            recent = deque()
        while recent and recent[0] <= now - self._window_s + ROUNDING_S:
            recent.popleft()
        if len(recent) >= self._limit:
            return recent[0] + self._window_s - now
        recent.append(now)
        self._clients.admitted(key, recent, now)
        return 0.0

    def _idle(self, recent: deque[float], now: float) -> bool:
        """Whether no admitted request of a client is left in the window at ``now``."""
        return recent[-1] <= now - self._window_s + ROUNDING_S


class SteadyRateLimiter:
    """``rate_per_s`` requests per second per client in the long run, in bursts of up to ``burst``.

    Light, for every request: the generic cell rate algorithm in its virtual-scheduling form
    (ITU-T Recommendation I.371) keeps one instant per client, its theoretical arrival time
    ``tat``, in seconds of the monotonic clock. With the emission interval ``T = 1 / rate_per_s``
    and the tolerance ``tau = (burst - 1) * T``, both in seconds, a request at ``t`` is admitted
    when ``max(tat, t) - t <= tau``, and ``tat`` becomes ``max(tat, t) + T``; otherwise it waits
    ``max(tat, t) - t - tau`` seconds. In any interval of ``d`` seconds at most
    ``burst + floor(d * rate_per_s)`` requests are admitted. A client with ``tat <= t`` is in the
    state of a new one, so it is forgotten.
    """

    def __init__(
        self,
        *,
        rate_per_s: float,
        burst: int,
        clock: Callable[[], float] = time.monotonic,
        secret: bytes | None = None,
    ) -> None:
        """Count requests in memory, timed in seconds by a monotonic ``clock``."""
        if rate_per_s <= 0 or burst < 1:
            message = "a steady rate needs a positive rate and bursts of at least one request"
            raise ValueError(message)
        self._interval_s = 1 / rate_per_s
        self._tolerance_s = (burst - 1) * self._interval_s
        self._clock = clock
        self._clients: ClientTable[float] = ClientTable(secret, idle=_caught_up)

    def wait(self, address: str) -> float:
        """Count a request from ``address``: 0 if it is admitted, else the seconds to wait."""
        now = self._clock()
        key = self._clients.key(address)
        stored = self._clients.state(key)
        tat = now if stored is None else max(stored, now)
        early_s = tat - now - self._tolerance_s
        if early_s > ROUNDING_S:
            return early_s
        self._clients.admitted(key, tat + self._interval_s, now)
        return 0.0


def _caught_up(tat: float, now: float) -> bool:
    """Whether a client's theoretical arrival time is no later than ``now``."""
    return tat <= now


def address_from(header: str | None) -> Callable[[Request], str]:
    """How to read the client address: from ``header`` when a trusted proxy sets it, else the peer.

    A missing or empty header counts as :data:`UNKNOWN_CLIENT`: requests are never left unlimited.
    """

    def address(request: Request) -> str:
        if header is not None:
            return request.headers.get(header, "").strip() or UNKNOWN_CLIENT
        return UNKNOWN_CLIENT if request.client is None else request.client.host

    return address


def requests_within(
    limiter: Limiter, client_address: Callable[[Request], str]
) -> Callable[[Request], Awaitable[None]]:
    """A dependency that refuses the requests of a client beyond ``limiter`` (D-0067).

    It is asynchronous so that it runs on the event loop, like every use of the limiters.
    """

    async def limit_requests(request: Request) -> None:
        wait = limiter.wait(client_address(request))
        if wait > 0:
            raise RateLimitedError(wait, problem_type=TOO_MANY_REQUESTS, what="requests")

    return limit_requests
