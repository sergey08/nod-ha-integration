"""Detect pending legacy migration and ask before recovering it.

Detection is read-only: it raises a fixable repair issue and never rewrites
app options, pairing keys or restarts apps. Recovery runs only when the
user confirms the repair flow (see repairs.py), so a pending marker or
checkpoint is kept until then instead of being acted on in the background.
"""

from asyncio import Lock
from datetime import timedelta
import logging

from homeassistant.components.hassio import handler as hassio_handler
from homeassistant.components.hassio.handler import HassioAPIError, get_supervisor_client
from homeassistant.core import callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store

from .migration_recovery import pending_plan, recover_pending
from .pairing_channel import PairingChannelError
from .pairing_journal import PairingJournal
from .pairing_supervisor import activate_worker
from .pairing_transport import supervisor_passthrough

_LOGGER = logging.getLogger(__name__)
DOMAIN = "nod"


def issue_id(entry):
    """Return the repair issue id for one config entry."""
    return f"migration_recovery_{entry.entry_id}"


def _stores(hass, entry):
    store = Store(hass, 1, f"nod.migration.{entry.entry_id}", private=True)
    journal = PairingJournal(Store(hass, 1, f"nod.pairing.{entry.entry_id}", private=True))
    return store, journal


def _read_logs(hass):
    async def read_logs(path, *, params):
        try:
            return await supervisor_passthrough(hass, hassio_handler).send_command(
                path, method="get", return_text=True, params=params,
            )
        except HassioAPIError:
            raise PairingChannelError("pairing persistence could not be verified") from None

    return read_logs


async def async_run_confirmed_recovery(hass, entry):
    """Run recovery once after user confirmation; return roles still pending."""
    prefix = entry.data["prefix"]
    client = get_supervisor_client(hass)
    store, journal = _stores(hass, entry)
    read_logs = _read_logs(hass)
    locks = hass.data.setdefault("nod_pairing_locks", {})
    async with locks.setdefault(prefix, Lock()):
        async def activate(role):
            await activate_worker(
                client.addons, prefix, role, supervisor=client,
                read_logs=read_logs, journal=journal,
            )

        await recover_pending(client.addons, prefix, store, read_logs, activate)
        remaining = await pending_plan(client.addons, prefix, store, read_logs)
    if not remaining:
        ir.async_delete_issue(hass, DOMAIN, issue_id(entry))
    return remaining


def async_setup_recovery(hass, entry):
    """Poll read-only for a pending migration and raise a repair issue."""
    prefix = entry.data["prefix"]
    client = get_supervisor_client(hass)
    store, _journal = _stores(hass, entry)
    read_logs = _read_logs(hass)
    task = None
    last_error = None

    async def detect():
        nonlocal last_error
        try:
            plan = await pending_plan(client.addons, prefix, store, read_logs)
        except Exception as err:
            # Never include app settings, credentials or exception messages.
            error_kind = type(err).__name__
            if error_kind != last_error:
                _LOGGER.warning("Nod migration detection needs attention (%s)", error_kind)
                last_error = error_kind
            return
        last_error = None
        if plan:
            ir.async_create_issue(
                hass,
                DOMAIN,
                issue_id(entry),
                is_fixable=True,
                is_persistent=True,
                severity=ir.IssueSeverity.WARNING,
                translation_key="migration_recovery",
                data={"entry_id": entry.entry_id},
            )
        else:
            ir.async_delete_issue(hass, DOMAIN, issue_id(entry))

    @callback
    def schedule(_now=None):
        nonlocal task
        if task is None or task.done():
            task = hass.async_create_task(detect())

    @callback
    def cancel():
        if task is not None and not task.done():
            task.cancel()

    entry.async_on_unload(async_track_time_interval(hass, schedule, timedelta(minutes=1)))
    entry.async_on_unload(cancel)
    schedule()
