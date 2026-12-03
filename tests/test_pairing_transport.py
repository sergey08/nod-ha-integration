"""Supervisor transport compatibility across Home Assistant releases."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location(
    "pairing_transport", Path(__file__).parents[1] / "custom_components/nod/pairing_transport.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class TransportCompatibilityTest(unittest.TestCase):
    def test_new_core_uses_accessor_without_legacy_constant(self):
        hass = object()
        transport = object()
        handler = SimpleNamespace(get_supervisor_passthrough_client=lambda actual: transport if actual is hass else None)
        self.assertIs(module.supervisor_passthrough(hass, handler, SimpleNamespace()), transport)

    def test_legacy_core_uses_data_component(self):
        transport = object()
        hass = SimpleNamespace(data={"hassio": transport})
        self.assertIs(module.supervisor_passthrough(hass, SimpleNamespace(), SimpleNamespace(DATA_COMPONENT="hassio")), transport)
