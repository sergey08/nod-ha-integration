"""Select Core's Supervisor passthrough transport across HA versions."""


def supervisor_passthrough(hass, handler, const):
    """Use the public accessor when available, otherwise the legacy key."""
    accessor = getattr(handler, "get_supervisor_passthrough_client", None)
    if accessor is not None:
        return accessor(hass)
    return hass.data[const.DATA_COMPONENT]
