"""Geographic positions."""

import itertools
import math
from dataclasses import dataclass

from railspot_api.domain.errors import DomainError


@dataclass(frozen=True, slots=True)
class GeoPoint:
    """Position on the WGS 84 ellipsoid (EPSG:4326), in decimal degrees.

    Latitude is positive north of the equator and longitude positive east of Greenwich; altitude
    is not modelled. Values are kept as given by the source: no rounding and no datum conversion.
    """

    lat: float
    lon: float

    def __post_init__(self) -> None:
        """Reject non-finite or out-of-range coordinates and store them as floats."""
        for name, value, limit in (("latitude", self.lat, 90.0), ("longitude", self.lon, 180.0)):
            if not math.isfinite(value) or abs(value) > limit:
                message = (
                    f"{name} must be a finite number in [-{limit:g}, {limit:g}], got {value!r}"
                )
                raise DomainError(message)
        object.__setattr__(self, "lat", float(self.lat))
        object.__setattr__(self, "lon", float(self.lon))


WGS84_SEMI_MAJOR_AXIS_M = 6_378_137.0
WGS84_FLATTENING = 1 / 298.257223563
_WGS84_E2 = WGS84_FLATTENING * (2 - WGS84_FLATTENING)


@dataclass(frozen=True, slots=True)
class LocalPlane:
    """A plane tangent to the WGS 84 ellipsoid at ``origin``, for distances within a station.

    Formulas
        ``x = N(phi0) * cos(phi0) * (lambda - lambda0)`` points east and
        ``y = M(phi0) * (phi - phi0)`` points north, in metres, with angles in radians and
        ``M = a (1 - e^2) / (1 - e^2 sin^2 phi0)^(3/2)`` and ``N = a / (1 - e^2 sin^2 phi0)^(1/2)``
        the meridional and prime-vertical radii of curvature of the ellipsoid at the origin.

    Limits
        The scale is exact at the origin. Away from it the east-west scale changes with
        ``cos(phi)``: within 2 km of the origin at the latitudes of Italy (36 to 47 degrees north),
        a distance is wrong by less than 5 parts in 10,000 (under 0.2 m over a 400 m platform).
        Altitude is ignored.
    """

    origin: GeoPoint

    def _scales(self) -> tuple[float, float]:
        """Metres per radian of longitude and of latitude at the origin."""
        phi0 = math.radians(self.origin.lat)
        sine = math.sin(phi0)
        denominator = 1 - _WGS84_E2 * sine * sine
        meridional = WGS84_SEMI_MAJOR_AXIS_M * (1 - _WGS84_E2) / denominator**1.5
        prime_vertical = WGS84_SEMI_MAJOR_AXIS_M / math.sqrt(denominator)
        return prime_vertical * math.cos(phi0), meridional

    def project(self, point: GeoPoint) -> tuple[float, float]:
        """``(x, y)`` of ``point`` in metres, east and north of the origin."""
        east, north = self._scales()
        return (
            east * math.radians(point.lon - self.origin.lon),
            north * math.radians(point.lat - self.origin.lat),
        )

    def unproject(self, x: float, y: float) -> GeoPoint:
        """The point at ``(x, y)`` metres east and north of the origin: the inverse of project."""
        east, north = self._scales()
        return GeoPoint(
            self.origin.lat + math.degrees(y / north), self.origin.lon + math.degrees(x / east)
        )

    def nearest_on(self, line: tuple[GeoPoint, ...], point: GeoPoint) -> tuple[float, GeoPoint]:
        """The distance from ``point`` to the polyline ``line``, and the nearest point on it."""
        px, py = self.project(point)
        best: tuple[float, float, float] | None = None
        for start, end in itertools.pairwise(self.project(p) for p in line):
            dx, dy = end[0] - start[0], end[1] - start[1]
            span = dx * dx + dy * dy
            share = 0.0 if span == 0 else ((px - start[0]) * dx + (py - start[1]) * dy) / span
            share = min(1.0, max(0.0, share))
            x, y = start[0] + share * dx, start[1] + share * dy
            distance = math.hypot(px - x, py - y)
            if best is None or distance < best[0]:
                best = (distance, x, y)
        if best is None:
            message = "a polyline needs two points"
            raise DomainError(message)
        return best[0], self.unproject(best[1], best[2])

    def distance_m(self, first: GeoPoint, second: GeoPoint) -> float:
        """Straight-line distance between two points of the station, in metres."""
        (x1, y1), (x2, y2) = self.project(first), self.project(second)
        return math.hypot(x2 - x1, y2 - y1)

    def length_m(self, line: tuple[GeoPoint, ...]) -> float:
        """Length of the polyline through ``line``, in metres."""
        return math.fsum(self.distance_m(a, b) for a, b in itertools.pairwise(line))
