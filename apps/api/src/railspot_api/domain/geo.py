"""Geographic positions."""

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
