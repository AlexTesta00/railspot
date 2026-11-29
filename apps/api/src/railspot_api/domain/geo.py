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

    def project(self, point: GeoPoint) -> tuple[float, float]:
        """``(x, y)`` of ``point`` in metres, east and north of the origin."""
        phi0 = math.radians(self.origin.lat)
        sine = math.sin(phi0)
        denominator = 1 - _WGS84_E2 * sine * sine
        meridional = WGS84_SEMI_MAJOR_AXIS_M * (1 - _WGS84_E2) / denominator**1.5
        prime_vertical = WGS84_SEMI_MAJOR_AXIS_M / math.sqrt(denominator)
        x = prime_vertical * math.cos(phi0) * math.radians(point.lon - self.origin.lon)
        y = meridional * math.radians(point.lat - self.origin.lat)
        return x, y

    def distance_m(self, first: GeoPoint, second: GeoPoint) -> float:
        """Straight-line distance between two points of the station, in metres."""
        (x1, y1), (x2, y2) = self.project(first), self.project(second)
        return math.hypot(x2 - x1, y2 - y1)

    def length_m(self, line: tuple[GeoPoint, ...]) -> float:
        """Length of the polyline through ``line``, in metres."""
        return math.fsum(self.distance_m(a, b) for a, b in itertools.pairwise(line))
