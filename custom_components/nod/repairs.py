"""Repair flow: confirm before recovering a legacy worker migration."""

import logging

import voluptuous as vol

from homeassistant.components.repairs import RepairsFlow

from .recovery_scheduler import DOMAIN, async_run_confirmed_recovery

_LOGGER = logging.getLogger(__name__)


class MigrationRecoveryRepairFlow(RepairsFlow):
    """Ask for explicit confirmation, then run recovery exactly once."""

    def __init__(self, entry_id):
        self._entry_id = entry_id

    async def async_step_init(self, user_input=None):
        """Show the confirmation form; recover only on submit."""
        if user_input is None:
            return self.async_show_form(step_id="init", data_schema=vol.Schema({}))
        entry = next(
            (item for item in self.hass.config_entries.async_entries(DOMAIN)
             if item.entry_id == self._entry_id),
            None,
        )
        if entry is None:
            return self.async_abort(reason="entry_not_found")
        try:
            remaining = await async_run_confirmed_recovery(self.hass, entry)
        except Exception as err:  # keep the issue so the user can retry
            _LOGGER.warning("Nod migration recovery failed (%s)", type(err).__name__)
            return self.async_show_form(
                step_id="init",
                data_schema=vol.Schema({}),
                errors={"base": "recovery_failed"},
            )
        if remaining:
            return self.async_show_form(
                step_id="init",
                data_schema=vol.Schema({}),
                errors={"base": "recovery_incomplete"},
            )
        return self.async_create_entry(title="", data={})


async def async_create_fix_flow(hass, issue_id, data):
    """Create the confirmation flow for a migration recovery issue."""
    return MigrationRecoveryRepairFlow((data or {}).get("entry_id"))
