"""The rolling-stock catalogue: read-only use cases."""

from typing import Protocol

from railspot_api.application.errors import NotFoundError
lazy from railspot_api.application.catalogue import Attribution, SourceRepository
lazy from railspot_api.domain.rolling_stock import UnitType


class RollingStockRepository(Protocol):
    """Reads the rolling-stock catalogue."""

    async def list_types(self) -> list[UnitType]:
        """Every type, ordered by id."""
        ...

    async def get_type(self, type_id: str) -> UnitType | None:
        """The type with ``type_id``, if any."""
        ...


class RollingStockCatalogue:
    """Rolling-stock types, each answer with the attributions it requires."""

    def __init__(self, types: RollingStockRepository, sources: SourceRepository) -> None:
        """Read through the given repositories."""
        self._types = types
        self._sources = sources

    async def list_types(self) -> tuple[list[UnitType], list[Attribution]]:
        """Every type; values RailSpot may not show are withheld."""
        policy = await self._sources.display_policy()
        types = [policy.unit_type(unit_type) for unit_type in await self._types.list_types()]
        sources = {source for unit_type in types for source in unit_type.sources()}
        return types, await self._sources.attributions(sources)

    async def unit_type(self, type_id: str) -> tuple[UnitType, list[Attribution]]:
        """One type.

        Raises:
            NotFoundError: if the catalogue has no such type.
        """
        unit_type = await self._types.get_type(type_id)
        if unit_type is None:
            raise NotFoundError(resource="rolling-stock type", identifier=type_id)
        shown = (await self._sources.display_policy()).unit_type(unit_type)
        return shown, await self._sources.attributions(shown.sources())
