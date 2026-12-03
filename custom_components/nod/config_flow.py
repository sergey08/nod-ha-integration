"""Adopt a Nod Server already installed through Home Assistant Supervisor."""

from asyncio import Lock, shield

import voluptuous as vol
from aiohasupervisor import SupervisorError

from homeassistant import config_entries
from homeassistant.helpers.storage import Store
from homeassistant.components.hassio import const as hassio_const, handler as hassio_handler
from homeassistant.components.hassio.handler import HassioAPIError, get_supervisor_client

from .inventory import ROLES, installed_servers
from .pairing_channel import PairingChannelError
from .pairing_journal import PairingJournal
from .pairing_transport import supervisor_passthrough
from .pairing_supervisor import (
    SUPERVISOR_ERRORS,
    PairingError,
    activate_worker,
    available_workers,
)


APP_CATALOG_URL = (
    "https://my.home-assistant.io/redirect/supervisor_add_addon_repository/"
    "?repository_url=https%3A%2F%2Fgithub.com%2Fsergey08%2Fhomeassistant-addons"
)
SETUP_GUIDE_URL = "https://github.com/sergey08/nod-ha-integration"


class NodFlow(config_entries.ConfigFlow, domain="nod"):
    """Configure version monitoring for an installed Nod Server."""

    VERSION = 1

    @staticmethod
    def async_get_options_flow(config_entry):
        """Open the optional component setup."""
        return NodOptionsFlow()

    async def async_step_user(self, user_input=None):
        """Select a server from Supervisor's installed app inventory."""
        try:
            apps = await get_supervisor_client(self.hass).addons.list()
        except (SupervisorError, TimeoutError):
            return self.async_abort(reason="supervisor_unavailable")
        servers = installed_servers({"slug": app.slug} for app in apps)
        if not servers:
            return self.async_abort(
                reason="no_server",
                description_placeholders={
                    "catalog_url": APP_CATALOG_URL,
                    "guide_url": SETUP_GUIDE_URL,
                },
            )

        slug = user_input.get("server") if user_input else None
        if slug not in servers:
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema(
                    {vol.Required("server", default=servers[0]): vol.In(servers)}
                ),
            )

        await self.async_set_unique_id(slug)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title="Nod",
            data={"prefix": slug.removesuffix(f"_{ROLES['Server']}")},
            description_placeholders={"guide_url": SETUP_GUIDE_URL},
        )


class NodOptionsFlow(config_entries.OptionsFlow):
    """Offer explicit activation for installed components."""

    async def async_step_init(self, user_input=None):
        """Show the installed optional components."""
        self.supervisor = get_supervisor_client(self.hass)
        self.addons = self.supervisor.addons
        self.prefix = self.config_entry.data["prefix"]
        try:
            roles = await available_workers(self.addons, self.prefix)
        except SUPERVISOR_ERRORS:
            return self.async_abort(reason="supervisor_unavailable")
        if not roles:
            return self.async_abort(reason="no_workers")
        return self.async_show_menu(step_id="init", menu_options=roles)

    async def async_step_browser(self, user_input=None):
        """Confirm activation of Nod Browser."""
        return await self._async_confirm("browser", user_input)

    async def async_step_workspace(self, user_input=None):
        """Confirm activation of Nod Workspace."""
        return await self._async_confirm("workspace", user_input)

    async def _async_read_pairing_logs(self, path, *, params):
        """Read plain logs through Core's Supervisor transport."""
        try:
            return await supervisor_passthrough(self.hass, hassio_handler, hassio_const).send_command(
                path, method="get", return_text=True, params=params,
            )
        except HassioAPIError:
            raise PairingChannelError("pairing persistence could not be verified") from None

    async def _async_confirm(self, role, user_input):
        if user_input is None:
            return self.async_show_form(step_id=role, data_schema=vol.Schema({}))

        async def apply():
            # Browser and Workspace share the server options, even across flows.
            locks = self.hass.data.setdefault("nod_pairing_locks", {})
            async with locks.setdefault(self.prefix, Lock()):
                return await activate_worker(
                    self.addons, self.prefix, role, supervisor=self.supervisor,
                    read_logs=self._async_read_pairing_logs,
                    journal=PairingJournal(Store(self.hass, 1, f"nod.pairing.{self.config_entry.entry_id}", private=True)),
                )

        try:
            # Closing the dialog must not interrupt a Supervisor transaction.
            await shield(self.hass.async_create_task(apply()))
        except PairingError as err:
            return self.async_abort(reason=str(err))
        except SUPERVISOR_ERRORS:
            return self.async_abort(reason="supervisor_unavailable")
        return self.async_create_entry(title="", data=dict(self.config_entry.options))
