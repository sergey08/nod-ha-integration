"""Adopt a Nod Server already installed through Home Assistant Supervisor."""

import voluptuous as vol
from aiohasupervisor import SupervisorError

from homeassistant import config_entries
from homeassistant.components.hassio.handler import get_supervisor_client

from .inventory import ROLES, installed_servers


APP_CATALOG_URL = (
    "https://my.home-assistant.io/redirect/supervisor_add_addon_repository/"
    "?repository_url=https%3A%2F%2Fgithub.com%2Fsergey08%2Fhomeassistant-addons"
    "%23feat%2Fnod-home-assistant"
)
SETUP_GUIDE_URL = "https://github.com/sergey08/nod-ha-integration"


class NodFlow(config_entries.ConfigFlow, domain="nod"):
    """Configure version monitoring for an installed Nod Server."""

    VERSION = 1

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
