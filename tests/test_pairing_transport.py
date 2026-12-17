"""Supervisor transport uses only Core's public accessor (HA 2026.12+)."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location(
    "pairing_transport", Path(__file__).parents[1] / "custom_components/nod/pairing_transport.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class TransportTest(unittest.TestCase):
    def test_uses_public_accessor(self):
        hass = object()
        transport = object()
        handler = SimpleNamespace(
            get_supervisor_passthrough_client=lambda actual: transport if actual is hass else None
        )
        self.assertIs(module.supervisor_passthrough(hass, handler), transport)

    def test_no_private_fallback(self):
        # Without the public accessor there is no hass.data fallback to use.
        hass = SimpleNamespace(data={"hassio": object()})
        with self.assertRaises(AttributeError):
            module.supervisor_passthrough(hass, SimpleNamespace())

    def test_source_has_no_data_component(self):
        source = (Path(__file__).parents[1] / "custom_components/nod/pairing_transport.py").read_text()
        self.assertNotIn("DATA_COMPONENT", source)
        self.assertNotIn("hass.data", source)
