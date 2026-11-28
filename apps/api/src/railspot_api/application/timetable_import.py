"""Rules a timetable must meet before RailSpot imports it."""

lazy from datetime import date

from railspot_api.domain.sources import Need
lazy from railspot_api.domain.sources import DataSource


class TimetableImportRefusedError(RuntimeError):
    """The timetable may not be imported; the message says which rule refused it."""


def require_importable(
    source_id: str, source: DataSource | None, last_service_date: date, today: date
) -> None:
    """Refuse timetables of unknown, disabled or non-timetable sources, and expired timetables.

    Args:
        source_id: Registry id the timetable is imported under.
        source: The registry entry with that id, or ``None`` if there is none.
        last_service_date: Last service date the timetable covers.
        today: Current date in the timetable's time zone.

    Raises:
        TimetableImportRefusedError: if any rule is broken.
    """
    if source is None:
        message = f"source {source_id!r} is not in the registry: import the reference data first"
        raise TimetableImportRefusedError(message)
    if not source.enabled:
        message = f"source {source_id!r} is not enabled in the registry"
        raise TimetableImportRefusedError(message)
    if Need.TIMETABLE not in source.needs:
        message = f"source {source_id!r} is not registered as a timetable source"
        raise TimetableImportRefusedError(message)
    if last_service_date < today:
        message = f"the timetable ended on {last_service_date}: expired timetables are not imported"
        raise TimetableImportRefusedError(message)
