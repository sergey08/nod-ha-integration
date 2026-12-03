"""Schedule resumable migration without blocking Home Assistant setup."""

from asyncio import Lock
from datetime import timedelta
import logging

from homeassistant.components.hassio import const as hassio_const, handler as hassio_handler
from homeassistant.components.hassio.handler import HassioAPIError, get_supervisor_client
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store

from .migration_recovery import recover_pending
from .pairing_channel import PairingChannelError
from .pairing_journal import PairingJournal
from .pairing_supervisor import activate_worker
from .pairing_transport import supervisor_passthrough

_LOGGER = logging.getLogger(__name__)


def async_setup_recovery(hass, entry):
    """Poll only for the explicit pending marker and a durable recovery queue."""
    prefix = entry.data["prefix"]
    client = get_supervisor_client(hass)
    store = Store(hass, 1, f"nod.migration.{entry.entry_id}", private=True)
    journal = PairingJournal(Store(hass, 1, f"nod.pairing.{entry.entry_id}", private=True))
    task = None
    last_error = None

    async def read_logs(path, *, params):
        try:
            return await supervisor_passthrough(hass, hassio_handler, hassio_const).send_command(
                path, method="get", return_text=True, params=params,
            )
        except HassioAPIError:
            raise PairingChannelError("pairing persistence could not be verified") from None

    async def attempt():
        nonlocal last_error
        try:
            locks = hass.data.setdefault("nod_pairing_locks", {})
            async with locks.setdefault(prefix, Lock()):
                async def activate(role):
                    await activate_worker(
                        client.addons, prefix, role, supervisor=client,
                        read_logs=read_logs, journal=journal,
                    )

                await recover_pending(client.addons, prefix, store, read_logs, activate)
        except Exception as err:
            # Never include app settings, credentials or exception messages.
            error_kind = type(err).__name__
            if error_kind != last_error:
                _LOGGER.warning("Nod automatic migration needs attention (%s)", error_kind)
                last_error = error_kind
        else:
            last_error = None

    @callback
    def schedule(_now=None):
        nonlocal task
        if task is None or task.done():
            task = hass.async_create_task(attempt())

    @callback
    def cancel():
        if task is not None and not task.done():
            task.cancel()

    entry.async_on_unload(async_track_time_interval(hass, schedule, timedelta(minutes=1)))
    entry.async_on_unload(cancel)
    schedule()
