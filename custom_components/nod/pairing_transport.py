"""Supervisor passthrough transport through Core's public accessor."""


def supervisor_passthrough(hass, handler):
    """Return the Supervisor passthrough client (Home Assistant 2026.12+)."""
    return handler.get_supervisor_passthrough_client(hass)
