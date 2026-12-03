"""Nod integration."""
from homeassistant.const import Platform

from .recovery_scheduler import async_setup_recovery

async def async_setup_entry(hass, entry):
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    async_setup_recovery(hass, entry)
    return True

async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])
