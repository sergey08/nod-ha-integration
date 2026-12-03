"""Exercise successful activation and partial-failure recovery."""
import sys
import unittest
from dataclasses import dataclass, replace
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiohasupervisor import SupervisorError

# Import the adapter without loading Home Assistant via the integration package.
package = ModuleType("nod_test")
package.__path__ = [str(Path("custom_components/nod").resolve())]
sys.modules[package.__name__] = package
from nod_test.pairing_supervisor import PairingError, activate_worker, available_workers

SERVER = "abc_nod_native_preflight"
BROWSER = "abc_nod_browser_preflight"
WORKSPACE = "abc_nod_workspace_preflight"


@dataclass
class App:
    slug: str
    options: dict
    state: str = "started"
    protected: bool = True
    stdin: bool = False
    schema: list | None = None


class Supervisor:
    def __init__(self):
        self.apps = {
            SERVER: App(SERVER, {"https_enabled": True, "https_access_token": "private"}),
            BROWSER: App(BROWSER, {"remote_enabled": False}, state="stopped"),
            WORKSPACE: App(WORKSPACE, {"command_enabled": False}, state="stopped"),
        }
        self.fail_once = None
        self.actions = []

    async def list(self):
        return list(self.apps.values())

    async def addon_info(self, slug):
        return self.apps[slug]

    async def addon_config_validate(self, slug, config):
        return SimpleNamespace(valid=True)

    async def set_addon_options(self, slug, options):
        self.apps[slug] = replace(self.apps[slug], options=options.to_dict()["options"])
        self.actions.append(("write", slug))
        if self.fail_once == ("write", slug):
            self.fail_once = None
            raise TimeoutError

    async def restart_addon(self, slug):
        self.actions.append(("restart", slug))
        if self.fail_once == ("restart", slug):
            self.fail_once = None
            self.apps[slug] = replace(self.apps[slug], state="stopped")
            raise SupervisorError("synthetic start failure")

    async def start_addon(self, slug):
        self.actions.append(("start", slug))
        self.apps[slug] = replace(self.apps[slug], state="started")

    async def stop_addon(self, slug):
        self.actions.append(("stop", slug))
        self.apps[slug] = replace(self.apps[slug], state="stopped")


class SupervisorPairingTest(unittest.IsolatedAsyncioTestCase):
    async def test_detect_and_activate_independently(self):
        addons = Supervisor()
        self.assertEqual(await available_workers(addons, "other"), [])
        self.assertEqual(await available_workers(addons, "abc"), ["browser", "workspace"])
        await activate_worker(addons, "abc", "browser")
        self.assertEqual(addons.apps[WORKSPACE].state, "stopped")
        await activate_worker(addons, "abc", "workspace")
        server = addons.apps[SERVER].options
        self.assertEqual(server["https_access_token"], "private")
        self.assertNotEqual(server["browser_key"], server["workspace_key"])
        self.assertEqual(server["browser_key"], addons.apps[BROWSER].options["remote_key"])
        self.assertEqual(server["workspace_key"], addons.apps[WORKSPACE].options["remote_key"])

        actions = list(addons.actions)
        await activate_worker(addons, "abc", "workspace")
        self.assertEqual(addons.actions, actions)

    async def test_rollback_after_server_restart_fails(self):
        addons = Supervisor()
        before = dict(addons.apps)
        addons.fail_once = ("restart", SERVER)
        with self.assertRaisesRegex(PairingError, "^rolled_back$"):
            await activate_worker(addons, "abc", "browser")
        self.assertEqual(addons.apps, before)

    async def test_rollback_when_a_write_times_out_after_applying(self):
        addons = Supervisor()
        before = dict(addons.apps)
        addons.fail_once = ("write", SERVER)
        with self.assertRaisesRegex(PairingError, "^rolled_back$"):
            await activate_worker(addons, "abc", "browser")
        self.assertEqual(addons.apps, before)

    async def test_refuse_unprotected_worker(self):
        addons = Supervisor()
        addons.apps[BROWSER] = replace(addons.apps[BROWSER], protected=False)
        with self.assertRaisesRegex(PairingError, "^worker_unprotected$"):
            await activate_worker(addons, "abc", "browser")
        self.assertEqual(addons.actions, [])


    async def test_store_private_pairing_and_restore_after_restart_failure(self):
        addons = Supervisor()
        addons.apps[SERVER] = replace(addons.apps[SERVER], stdin=True)
        client = SimpleNamespace(addons=addons)
        mocked = AsyncMock()
        with patch("nod_test.pairing_supervisor.write_private_pairing", mocked):
            await activate_worker(addons, "abc", "browser", supervisor=client)
            browser_pair = mocked.await_args.args[2]["browser"]
            self.assertEqual(browser_pair["key"], addons.apps[BROWSER].options["remote_key"])

            addons.fail_once = ("restart", SERVER)
            with self.assertRaisesRegex(PairingError, "^rolled_back$"):
                await activate_worker(addons, "abc", "workspace", supervisor=client)

            self.assertIn("workspace", mocked.await_args_list[-2].args[2])
            self.assertEqual(mocked.await_args.args[2], {"browser": browser_pair})


    async def test_private_mode_updates_one_worker_and_restarts(self):
        addons = Supervisor()
        addons.apps[SERVER] = replace(addons.apps[SERVER], stdin=True, schema=[])
        mocked = AsyncMock()
        with patch("nod_test.pairing_supervisor.write_private_pairing", mocked):
            await activate_worker(addons, "abc", "browser", supervisor=SimpleNamespace(addons=addons))
        self.assertEqual(list(mocked.await_args.args[2]), ["browser"])
        self.assertEqual(mocked.await_args.kwargs["version"], 2)
        self.assertIn(("restart", SERVER), addons.actions)
        self.assertNotIn(("write", SERVER), addons.actions)

    async def test_private_mode_failure_reports_recovery_required(self):
        addons = Supervisor()
        addons.apps[SERVER] = replace(addons.apps[SERVER], stdin=True, schema=[])
        addons.fail_once = ("restart", SERVER)
        with patch("nod_test.pairing_supervisor.write_private_pairing", AsyncMock()):
            with self.assertRaisesRegex(PairingError, "^recovery_required$"):
                await activate_worker(addons, "abc", "browser", supervisor=SimpleNamespace(addons=addons))
        self.assertTrue(addons.apps[BROWSER].options["remote_key"])

    async def test_private_worker_writes_both_peers_before_restart(self):
        addons = Supervisor()
        addons.apps[SERVER] = replace(addons.apps[SERVER], stdin=True, schema=[])
        addons.apps[BROWSER] = replace(addons.apps[BROWSER], stdin=True, schema=[{"name": "remote_key"}])
        client = SimpleNamespace(addons=addons)
        with patch("nod_test.pairing_supervisor.write_private_worker", AsyncMock()) as worker_send, patch("nod_test.pairing_supervisor.write_private_pairing", AsyncMock()) as server_send:
            await activate_worker(addons, "abc", "browser", supervisor=client)
        self.assertEqual(worker_send.await_args.args[2]["remote_key"], server_send.await_args.args[2]["browser"]["key"])
        self.assertIn(("restart", SERVER), addons.actions)

    async def test_private_worker_failure_requests_recovery(self):
        addons = Supervisor()
        addons.apps[SERVER] = replace(addons.apps[SERVER], stdin=True, schema=[])
        addons.apps[BROWSER] = replace(addons.apps[BROWSER], stdin=True, schema=[{"name": "remote_key"}])
        from nod_test.pairing_channel import PairingChannelError
        with patch("nod_test.pairing_supervisor.write_private_worker", AsyncMock(side_effect=PairingChannelError())):
            with self.assertRaisesRegex(PairingError, "^recovery_required$"):
                await activate_worker(addons, "abc", "browser", supervisor=SimpleNamespace(addons=addons))
        self.assertTrue(addons.apps[BROWSER].options["remote_key"])

    async def test_private_worker_retries_same_key_after_uncertain_send(self):
        addons = Supervisor()
        addons.apps[SERVER] = replace(addons.apps[SERVER], stdin=True, schema=[])
        addons.apps[BROWSER] = replace(addons.apps[BROWSER], stdin=True, schema=[])
        client = SimpleNamespace(addons=addons)
        memory = {}
        journal = SimpleNamespace(
            get=AsyncMock(side_effect=lambda role: memory.get(role)),
            save=AsyncMock(side_effect=lambda role, data: memory.update({role: dict(data)})),
        )
        from nod_test.pairing_channel import PairingChannelError
        with patch("nod_test.pairing_supervisor.write_private_worker", AsyncMock(side_effect=[PairingChannelError(), None])) as send, patch("nod_test.pairing_supervisor.write_private_pairing", AsyncMock()):
            with self.assertRaisesRegex(PairingError, "^recovery_required$"):
                await activate_worker(addons, "abc", "browser", supervisor=client, journal=journal)
            first_key = memory["browser"]["remote_key"]
            await activate_worker(addons, "abc", "browser", supervisor=client, journal=journal)
            self.assertEqual(send.await_args.args[2]["remote_key"], first_key)
            self.assertEqual(memory["browser"]["remote_key"], first_key)


    async def test_private_worker_recovers_supervisor_legacy_key_after_schema_removed(self):
        for role, slug in (("browser", BROWSER), ("workspace", WORKSPACE)):
            with self.subTest(role=role):
                addons = Supervisor()
                addons.apps[SERVER] = replace(addons.apps[SERVER], stdin=True, schema=[])
                key = "a" * 64
                old_options = {"remote_enabled": True, "remote_key": key, "server_host": "abc-nod-native-preflight"}
                if role == "workspace":
                    old_options["command_enabled"] = True
                addons.apps[slug] = replace(addons.apps[slug], options=old_options, stdin=True, schema=[])
                journal = SimpleNamespace(get=AsyncMock(return_value=None), save=AsyncMock())
                with patch("nod_test.pairing_supervisor.write_private_worker", AsyncMock()) as worker_send, patch("nod_test.pairing_supervisor.write_private_pairing", AsyncMock()) as server_send:
                    await activate_worker(addons, "abc", role, supervisor=SimpleNamespace(addons=addons), journal=journal)
                self.assertEqual(worker_send.await_args.args[2]["remote_key"], key)
                self.assertEqual(server_send.await_args.args[2][role]["key"], key)
                self.assertEqual(journal.save.await_args.args[1]["remote_key"], key)
                self.assertNotIn(("write", slug), addons.actions)


    async def test_private_worker_recovers_key_retained_only_by_server(self):
        for role, slug, field in (
            ("browser", BROWSER, "browser_key"),
            ("workspace", WORKSPACE, "workspace_key"),
        ):
            with self.subTest(role=role):
                addons = Supervisor()
                key = "c" * 64
                addons.apps[SERVER] = replace(
                    addons.apps[SERVER], stdin=True, schema=[], options={field: key}
                )
                addons.apps[slug] = replace(
                    addons.apps[slug], stdin=True, schema=[], options={}
                )
                journal = SimpleNamespace(get=AsyncMock(return_value=None), save=AsyncMock())
                with patch("nod_test.pairing_supervisor.write_private_worker", AsyncMock()) as worker_send, patch("nod_test.pairing_supervisor.write_private_pairing", AsyncMock()) as server_send:
                    await activate_worker(addons, "abc", role, supervisor=SimpleNamespace(addons=addons), journal=journal)
                self.assertEqual(worker_send.await_args.args[2]["remote_key"], key)
                self.assertEqual(server_send.await_args.args[2][role]["key"], key)
                self.assertEqual(journal.save.await_args.args[1]["remote_key"], key)


    async def test_automatic_recovery_uses_existing_keys_for_both_roles(self):
        from nod_test.migration_recovery import recover_pending, PENDING, READY
        addons = Supervisor()
        browser_key, workspace_key = "a" * 64, "b" * 64
        addons.apps[SERVER] = replace(addons.apps[SERVER], stdin=True, schema=[], options={
            "browser_enabled": True, "browser_host": "abc-nod-browser-preflight",
            "browser_key": browser_key, "workspace_runtime_enabled": True,
            "workspace_host": "abc-nod-workspace-preflight", "workspace_key": workspace_key,
        })
        addons.apps[BROWSER] = replace(addons.apps[BROWSER], state="started", stdin=True, schema=[],
                                       options={"remote_key": browser_key})
        addons.apps[WORKSPACE] = replace(addons.apps[WORKSPACE], state="started", stdin=True, schema=[],
                                         options={"remote_key": workspace_key})
        memory = {}
        journal = SimpleNamespace(
            get=AsyncMock(side_effect=lambda role: memory.get(role)),
            save=AsyncMock(side_effect=lambda role, data: memory.update({role: dict(data)})),
        )
        class Queue:
            data = None
            async def async_load(self): return self.data
            async def async_save(self, data): self.data = dict(data)
            async def async_remove(self): self.data = None
        queue = Queue()
        logs = AsyncMock(return_value=PENDING)
        client = SimpleNamespace(addons=addons)
        async def activate(role):
            await activate_worker(addons, "abc", role, supervisor=client, journal=journal, read_logs=logs)
            logs.return_value = PENDING + "\n" + READY
        with patch("nod_test.pairing_supervisor.write_private_worker", AsyncMock()) as workers, patch("nod_test.pairing_supervisor.write_private_pairing", AsyncMock()) as server:
            await recover_pending(addons, "abc", queue, logs, activate)
            self.assertEqual([call.args[2]["remote_key"] for call in workers.await_args_list],
                             [browser_key, workspace_key])
            self.assertEqual([call.args[2][role]["key"] for call, role in zip(server.await_args_list, ("browser", "workspace"))],
                             [browser_key, workspace_key])
            await recover_pending(addons, "abc", queue, logs, activate)
            self.assertEqual(workers.await_count, 2)
        self.assertIsNone(queue.data)
