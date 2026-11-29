"""The walking speeds RailSpot assumes for connections: a documented assumption (Sprint 6).

The U.S. Manual on Uniform Traffic Control Devices, 2009 edition, Section 4E.06, times the
crossing of a road with a walking speed of 3 feet per second for slower pedestrians (paragraph 14)
and allows up to 4 feet per second where slower pedestrians can ask for more time (paragraph 08).
RailSpot assumes walkers on the level within that range; it has not been validated for passengers
changing trains in Italian stations, and it says nothing about stairs, lifts, luggage or crowds.
"""

from datetime import UTC, datetime

from railspot_api.domain.provenance import Known, Provenance, Status, Validation
from railspot_api.domain.transfer import SpeedRange

FOOT_M = 0.3048
"""The international foot, in metres."""
MUTCD_SECTION = "https://mutcd.fhwa.dot.gov/htm/2009/part4/part4e.htm"

WALKING_SPEEDS = Known(
    SpeedRange(slow_m_s=3 * FOOT_M, fast_m_s=4 * FOOT_M),
    Provenance(
        source="fhwa-mutcd",
        retrieved_at=datetime(2026, 11, 29, 20, 35, tzinfo=UTC),
        status=Status.OBSERVED,
        evidence=MUTCD_SECTION,
        validation=Validation.UNVERIFIED,
        note=(
            "Design walking speeds of U.S. signal timing, 3 to 4 feet per second (MUTCD 2009, "
            "Section 4E.06), assumed for walking on the level; not validated in Italian stations."
        ),
    ),
)
