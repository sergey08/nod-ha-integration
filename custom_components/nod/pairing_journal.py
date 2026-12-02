"""Persist a pairing before sending it so an interrupted activation can retry."""

from copy import deepcopy


class PairingJournal:
    """Keep independent worker credentials in Home Assistant private storage."""

    def __init__(self, store):
        self._store = store

    async def get(self, role):
        data = await self._store.async_load() or {}
        value = data.get(role)
        return deepcopy(value) if value is not None else None

    async def save(self, role, options):
        if role not in ("browser", "workspace"):
            raise ValueError("Invalid worker role")
        data = await self._store.async_load() or {}
        data[role] = deepcopy(options)
        await self._store.async_save(data)
