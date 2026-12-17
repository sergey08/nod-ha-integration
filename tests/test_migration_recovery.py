"""Exercise confirmed legacy migration and interruption recovery."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

spec = importlib.util.spec_from_file_location('migration_recovery', Path(__file__).parents[1] / 'custom_components/nod/migration_recovery.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class Store:
    def __init__(self): self.data = None
    async def async_load(self): return self.data
    async def async_save(self, data): self.data = dict(data)
    async def async_remove(self): self.data = None

class Addons:
    def __init__(self):
        self.server = SimpleNamespace(slug='abc_nod_native_preflight', state='started', stdin=True, options={
            'browser_enabled': True, 'browser_host':'abc-nod-browser-preflight', 'browser_key':'a'*64,
            'workspace_runtime_enabled': True, 'workspace_host':'abc-nod-workspace-preflight', 'workspace_key':'b'*64})
        self.apps = {self.server.slug:self.server}
        for role, key in [('browser','a'), ('workspace','b')]:
            slug = f'abc_nod_{role}_preflight'
            self.apps[slug] = SimpleNamespace(slug=slug, state='started', protected=True, options={'remote_key':key*64})
    async def addon_info(self, slug): return self.apps[slug]
    async def list(self): return list(self.apps.values())

class Tests(IsolatedAsyncioTestCase):
    async def test_recovers_both_then_clears_checkpoint(self):
        apps, store = Addons(), Store()
        logs, activate = AsyncMock(return_value=m.PENDING), AsyncMock()
        await m.recover_pending(apps, 'abc', store, logs, activate)
        self.assertEqual([x.args[0] for x in activate.await_args_list], ['browser','workspace'])
        self.assertIsNone(store.data)
    async def test_interruption_keeps_remaining_role_for_retry_even_if_server_ready(self):
        apps, store = Addons(), Store()
        logs = AsyncMock(return_value=m.PENDING)
        activate = AsyncMock(side_effect=[None, TimeoutError()])
        with self.assertRaises(TimeoutError): await m.recover_pending(apps,'abc',store,logs,activate)
        self.assertEqual(store.data['pending'], ['workspace'])
        logs.return_value = m.READY
        activate = AsyncMock()
        await m.recover_pending(apps,'abc',store,logs,activate)
        activate.assert_awaited_once_with('workspace')
        self.assertIsNone(store.data)
    async def test_stale_pending_followed_by_ready_does_nothing(self):
        apps, store, activate = Addons(), Store(), AsyncMock()
        await m.recover_pending(apps,'abc',store,AsyncMock(return_value=m.PENDING+'\n'+m.READY),activate)
        activate.assert_not_awaited()
    async def test_conflict_stops_before_changing_either_worker(self):
        apps, store, activate = Addons(), Store(), AsyncMock()
        apps.apps['abc_nod_workspace_preflight'].options['remote_key'] = 'c'*64
        with self.assertRaises(m.MigrationRecoveryError):
            await m.recover_pending(apps,'abc',store,AsyncMock(return_value=m.PENDING),activate)
        self.assertIsNone(store.data)
        activate.assert_not_awaited()
    async def test_disabled_missing_and_unprotected_are_never_activated(self):
        apps, store, activate = Addons(), Store(), AsyncMock()
        apps.server.options['browser_enabled'] = False
        del apps.apps['abc_nod_workspace_preflight']
        await m.recover_pending(apps,'abc',store,AsyncMock(return_value=m.PENDING),activate)
        activate.assert_not_awaited()
        apps, store = Addons(), Store()
        apps.apps['abc_nod_browser_preflight'].protected = False
        with self.assertRaises(m.MigrationRecoveryError):
            await m.recover_pending(apps,'abc',store,AsyncMock(return_value=m.PENDING),activate)
        activate.assert_not_awaited()
    async def test_duplicate_keys_rejected_before_checkpoint(self):
        apps, store, activate = Addons(), Store(), AsyncMock()
        apps.server.options['workspace_key'] = 'a'*64
        apps.apps['abc_nod_workspace_preflight'].options['remote_key'] = 'a'*64
        with self.assertRaises(m.MigrationRecoveryError):
            await m.recover_pending(apps,'abc',store,AsyncMock(return_value=m.PENDING),activate)
        activate.assert_not_awaited()
        self.assertIsNone(store.data)

    async def test_stopped_component_is_deferred_without_blocking_running_one(self):
        apps, store, activate = Addons(), Store(), AsyncMock()
        apps.apps['abc_nod_browser_preflight'].state = 'stopped'
        await m.recover_pending(apps, 'abc', store, AsyncMock(return_value=m.PENDING), activate)
        activate.assert_awaited_once_with('workspace')
        self.assertEqual(store.data['pending'], ['browser'])
        apps.apps['abc_nod_browser_preflight'].state = 'started'
        activate.reset_mock()
        await m.recover_pending(apps, 'abc', store, AsyncMock(return_value=m.READY), activate)
        activate.assert_awaited_once_with('browser')
        self.assertIsNone(store.data)

    async def test_uninstalled_worker_is_removed_from_existing_checkpoint(self):
        apps, store, activate = Addons(), Store(), AsyncMock()
        store.data = {'version': 1, 'pending': ['browser', 'workspace']}
        del apps.apps['abc_nod_browser_preflight']
        await m.recover_pending(apps, 'abc', store, AsyncMock(return_value=m.READY), activate)
        activate.assert_awaited_once_with('workspace')
        self.assertIsNone(store.data)

class PendingPlanTest(IsolatedAsyncioTestCase):
    async def test_pending_plan_is_read_only(self):
        apps, store = Addons(), Store()
        plan = await m.pending_plan(apps, 'abc', store, AsyncMock(return_value=m.PENDING))
        self.assertEqual(plan, ['browser', 'workspace'])
        self.assertIsNone(store.data)  # detection must not checkpoint or change apps

    async def test_pending_plan_without_marker_is_empty(self):
        apps, store = Addons(), Store()
        plan = await m.pending_plan(apps, 'abc', store, AsyncMock(return_value=m.READY))
        self.assertEqual(plan, [])
        self.assertIsNone(store.data)

    async def test_pending_plan_returns_checkpoint_without_reading_logs(self):
        apps, store = Addons(), Store()
        store.data = {'version': 1, 'pending': ['workspace']}
        logs = AsyncMock(side_effect=AssertionError('logs must not be read'))
        self.assertEqual(await m.pending_plan(apps, 'abc', store, logs), ['workspace'])
