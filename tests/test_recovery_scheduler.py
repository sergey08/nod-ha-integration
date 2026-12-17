"""Detection only raises a repair issue; recovery needs confirmation."""
import asyncio
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = Path(__file__).parents[1] / 'custom_components/nod'

class FakeStore:
    def __init__(self, *args, **kwargs): pass

class FakeEntry:
    data = {'prefix': 'abc'}
    entry_id = 'entry'
    def __init__(self): self.callbacks = []
    def async_on_unload(self, callback): self.callbacks.append(callback)

class FakeHass:
    def __init__(self): self.data = {}; self.tasks = []
    def async_create_task(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.append(task)
        return task

class SchedulerTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.scheduled = []
        self.removed = []
        self.package = 'nod_scheduler_test'
        self.modules = {}
        def module(name):
            value = types.ModuleType(name)
            self.modules[name] = value
            return value
        for name in ['homeassistant', 'homeassistant.components', 'homeassistant.components.hassio',
                     'homeassistant.components.hassio.handler', 'homeassistant.core',
                     'homeassistant.helpers', 'homeassistant.helpers.event',
                     'homeassistant.helpers.issue_registry', 'homeassistant.helpers.storage',
                     self.package]:
            module(name)
        self.modules[self.package].__path__ = [str(ROOT)]
        handler = self.modules['homeassistant.components.hassio.handler']
        handler.HassioAPIError = type('HassioAPIError', (Exception,), {})
        handler.get_supervisor_client = lambda hass: types.SimpleNamespace(addons=object())
        self.modules['homeassistant.core'].callback = lambda fn: fn
        def interval(hass, fn, duration):
            self.scheduled.append(fn)
            return lambda: self.removed.append(True)
        self.modules['homeassistant.helpers.event'].async_track_time_interval = interval
        self.modules['homeassistant.helpers.storage'].Store = FakeStore
        ir = self.modules['homeassistant.helpers.issue_registry']
        ir.IssueSeverity = types.SimpleNamespace(WARNING='warning')
        ir.async_create_issue = MagicMock()
        ir.async_delete_issue = MagicMock()
        self.ir = ir
        migration = module(self.package + '.migration_recovery')
        migration.pending_plan = AsyncMock(return_value=[])
        migration.recover_pending = AsyncMock()
        self.pending = migration.pending_plan
        self.recover = migration.recover_pending
        module(self.package + '.pairing_channel').PairingChannelError = type('PairingChannelError', (Exception,), {})
        module(self.package + '.pairing_journal').PairingJournal = lambda store: store
        module(self.package + '.pairing_supervisor').activate_worker = AsyncMock()
        module(self.package + '.pairing_transport').supervisor_passthrough = lambda *args: None
        self.patch = patch.dict(sys.modules, self.modules)
        self.patch.start()
        spec = importlib.util.spec_from_file_location(self.package + '.recovery_scheduler', ROOT / 'recovery_scheduler.py')
        self.scheduler = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.scheduler)

    async def asyncTearDown(self): self.patch.stop()

    async def test_pending_creates_fixable_issue_without_recovering(self):
        self.pending.return_value = ['browser']
        hass, entry = FakeHass(), FakeEntry()
        self.scheduler.async_setup_recovery(hass, entry)
        await asyncio.gather(*hass.tasks)
        self.recover.assert_not_awaited()
        self.ir.async_create_issue.assert_called_once()
        args, kwargs = self.ir.async_create_issue.call_args
        self.assertEqual(args[:3], (hass, 'nod', 'migration_recovery_entry'))
        self.assertTrue(kwargs['is_fixable'])
        self.assertEqual(kwargs['translation_key'], 'migration_recovery')
        self.assertEqual(kwargs['data'], {'entry_id': 'entry'})

    async def test_no_pending_no_issue_and_stale_issue_deleted(self):
        hass, entry = FakeHass(), FakeEntry()
        self.scheduler.async_setup_recovery(hass, entry)
        await asyncio.gather(*hass.tasks)
        self.ir.async_create_issue.assert_not_called()
        self.ir.async_delete_issue.assert_called_once_with(hass, 'nod', 'migration_recovery_entry')
        self.recover.assert_not_awaited()

    async def test_confirmed_recovery_runs_once_and_deletes_issue(self):
        hass, entry = FakeHass(), FakeEntry()
        remaining = await self.scheduler.async_run_confirmed_recovery(hass, entry)
        self.assertEqual(remaining, [])
        self.recover.assert_awaited_once()
        self.ir.async_delete_issue.assert_called_once_with(hass, 'nod', 'migration_recovery_entry')

    async def test_confirmed_recovery_keeps_issue_while_roles_pending(self):
        self.pending.return_value = ['browser']
        hass, entry = FakeHass(), FakeEntry()
        remaining = await self.scheduler.async_run_confirmed_recovery(hass, entry)
        self.assertEqual(remaining, ['browser'])
        self.ir.async_delete_issue.assert_not_called()

    async def test_detection_error_does_not_expose_or_prevent_retry(self):
        self.pending.side_effect = [ValueError('secret-not-for-logs'), []]
        hass, entry = FakeHass(), FakeEntry()
        with self.assertLogs(self.scheduler._LOGGER, level='WARNING') as logs:
            self.scheduler.async_setup_recovery(hass, entry)
            await asyncio.gather(*hass.tasks)
        self.assertNotIn('secret-not-for-logs', ' '.join(logs.output))
        self.scheduled[0](None)
        await asyncio.gather(*hass.tasks)
        self.assertEqual(self.pending.await_count, 2)
        for callback in entry.callbacks: callback()
        self.assertEqual(self.removed, [True])
