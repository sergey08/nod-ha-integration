"""Repair flow shows confirmation first and recovers only on submit."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

ROOT = Path(__file__).parents[1] / 'custom_components/nod'

class FakeRepairsFlow:
    hass = None
    def async_show_form(self, **kwargs): return {'type': 'form', **kwargs}
    def async_create_entry(self, **kwargs): return {'type': 'create_entry', **kwargs}
    def async_abort(self, **kwargs): return {'type': 'abort', **kwargs}

class RepairsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.package = 'nod_repairs_test'
        self.modules = {}
        def module(name):
            value = types.ModuleType(name)
            self.modules[name] = value
            return value
        for name in ['voluptuous', 'homeassistant', 'homeassistant.components',
                     'homeassistant.components.repairs', self.package]:
            module(name)
        self.modules['voluptuous'].Schema = lambda schema: schema
        self.modules['homeassistant.components.repairs'].RepairsFlow = FakeRepairsFlow
        self.modules[self.package].__path__ = [str(ROOT)]
        scheduler = module(self.package + '.recovery_scheduler')
        scheduler.DOMAIN = 'nod'
        scheduler.async_run_confirmed_recovery = AsyncMock(return_value=[])
        self.run_recovery = scheduler.async_run_confirmed_recovery
        self.patch = patch.dict(sys.modules, self.modules)
        self.patch.start()
        spec = importlib.util.spec_from_file_location(self.package + '.repairs', ROOT / 'repairs.py')
        self.repairs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.repairs)
        self.entry = types.SimpleNamespace(entry_id='entry')
        self.hass = types.SimpleNamespace(
            config_entries=types.SimpleNamespace(async_entries=lambda domain: [self.entry])
        )

    async def asyncTearDown(self): self.patch.stop()

    async def _flow(self):
        flow = await self.repairs.async_create_fix_flow(self.hass, 'migration_recovery_entry', {'entry_id': 'entry'})
        flow.hass = self.hass
        return flow

    async def test_form_first_without_recovering(self):
        flow = await self._flow()
        result = await flow.async_step_init()
        self.assertEqual(result['type'], 'form')
        self.run_recovery.assert_not_awaited()

    async def test_confirmation_recovers_exactly_once(self):
        flow = await self._flow()
        result = await flow.async_step_init({})
        self.assertEqual(result['type'], 'create_entry')
        self.run_recovery.assert_awaited_once_with(self.hass, self.entry)

    async def test_failure_keeps_form_for_retry(self):
        self.run_recovery.side_effect = RuntimeError('boom')
        flow = await self._flow()
        result = await flow.async_step_init({})
        self.assertEqual(result['type'], 'form')
        self.assertEqual(result['errors'], {'base': 'recovery_failed'})

    async def test_missing_entry_aborts(self):
        flow = await self.repairs.async_create_fix_flow(self.hass, 'x', {'entry_id': 'gone'})
        flow.hass = self.hass
        result = await flow.async_step_init({})
        self.assertEqual(result, {'type': 'abort', 'reason': 'entry_not_found'})
        self.run_recovery.assert_not_awaited()
