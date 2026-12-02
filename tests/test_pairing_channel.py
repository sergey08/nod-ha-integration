"""Test receipt matching without a Supervisor or app process."""

import json
import runpy
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiohasupervisor import SupervisorClient, SupervisorError
from aiohasupervisor.const import ResponseType
from aiohttp import ClientSession
from aiohttp import web
from aiohttp.test_utils import TestServer

channel = runpy.run_path("custom_components/nod/pairing_channel.py")
write_pairing = channel["write_private_pairing"]
write_worker = channel["write_private_worker"]
ChannelError = channel["PairingChannelError"]
SERVER = "abc_nod_native_preflight"


class PairingChannelTest(unittest.IsolatedAsyncioTestCase):
    async def test_waits_for_matching_receipt_even_if_send_times_out(self):
        client = SimpleNamespace(addons=SimpleNamespace(write_addon_stdin=AsyncMock()))
        ids = []

        async def send(slug, payload):
            self.assertEqual(slug, SERVER)
            message = json.loads(payload)
            self.assertEqual(message["version"], 1)
            ids.append(message["id"])
            raise TimeoutError

        async def logs(*args, **kwargs):
            return f"line\nNOD_PAIRING_COMMITTED {ids[0]}\n"

        client.addons.write_addon_stdin.side_effect = send
        await write_pairing(client, SERVER, {}, read_logs=logs)
        client.addons.write_addon_stdin.assert_awaited_once()

    async def test_ignores_receipt_for_another_attempt_and_surfaces_rejection(self):
        client = SimpleNamespace(addons=SimpleNamespace(write_addon_stdin=AsyncMock()))
        receipt_id = "1" * 32
        read_logs = AsyncMock(side_effect=[
            "NOD_PAIRING_COMMITTED " + "2" * 32,
            "NOD_PAIRING_REJECTED " + receipt_id,
        ])
        with patch.dict(write_pairing.__globals__, uuid4=lambda: SimpleNamespace(hex=receipt_id)):
            with self.assertRaisesRegex(ChannelError, "configuration rejected"):
                await write_pairing(client, SERVER, {}, read_logs=read_logs)
        self.assertEqual(read_logs.await_count, 2)

    async def test_invalid_slug_never_reaches_supervisor(self):
        with self.assertRaisesRegex(ChannelError, "invalid server identity"):
            await write_pairing(None, "../nod_native_preflight", {})

    async def test_missing_receipt_transport_fails_before_sending(self):
        send = AsyncMock()
        client = SimpleNamespace(addons=SimpleNamespace(write_addon_stdin=send))
        with self.assertRaisesRegex(ChannelError, "receipt transport is unavailable"):
            await write_pairing(client, SERVER, {})
        send.assert_not_awaited()

    async def test_reads_receipt_with_supervisor_strict_accept(self):
        received = []
        calls = []

        async def stdin(request):
            self.assertEqual(request.headers.get("Authorization"), "Bearer ci-token")
            received.append(json.loads(await request.read()))
            return web.json_response({"result": "ok", "data": {}})

        async def latest(request):
            self.assertEqual(request.headers.get("Authorization"), "Bearer ci-token")
            self.assertEqual(request.query.get("lines"), "100")
            accept = request.headers.get("Accept")
            calls.append(accept)
            # Supervisor 2026.11.0 compares the entire header to this allowlist.
            if accept and accept not in {"text/plain", "text/x-log", "*/*"}:
                return web.json_response({"result": "error", "message": "Invalid content type requested"}, status=400)
            return web.Response(text=f"NOD_PAIRING_COMMITTED {received[0]['id']}\n")

        app = web.Application()
        path = f"/addons/{SERVER}/logs/latest"
        app.router.add_post(f"/addons/{SERVER}/stdin", stdin)
        app.router.add_get(path, latest)
        async with TestServer(app) as server, ClientSession() as session:
            async with SupervisorClient(str(server.make_url("/")), "ci-token") as client:
                with self.assertRaises(SupervisorError):
                    await client._client.get(
                        path.lstrip("/"), params={"lines": "100"}, response_type=ResponseType.TEXT
                    )

                async def core_read(log_path, *, params):
                    async with session.get(
                        server.make_url(log_path),
                        params=params,
                        headers={"Authorization": "Bearer ci-token"},
                    ) as response:
                        response.raise_for_status()
                        return await response.text()

                await write_pairing(client, SERVER, {}, read_logs=core_read)
        self.assertEqual(calls, ["text/plain, */*", "*/*"])
        self.assertEqual(len(received), 1)
        self.assertEqual(received[0]["pairings"], {})

    async def test_partial_update_includes_only_one_worker(self):
        client = SimpleNamespace(addons=SimpleNamespace(write_addon_stdin=AsyncMock()))
        seen = []

        async def send(slug, payload):
            seen.append(json.loads(payload))

        async def read_logs(*args, **kwargs):
            return "NOD_PAIRING_COMMITTED " + seen[0]["id"]

        client.addons.write_addon_stdin.side_effect = send
        pairing = {"browser": {"enabled": True, "host": "abc-nod-browser-preflight", "key": "a" * 64}}
        await write_pairing(client, SERVER, pairing, read_logs=read_logs, version=2)
        self.assertEqual(seen[0]["version"], 2)
        self.assertEqual(seen[0]["pairings"], pairing)

    async def test_partial_update_rejects_multiple_workers_before_send(self):
        client = SimpleNamespace(addons=SimpleNamespace(write_addon_stdin=AsyncMock()))
        with self.assertRaisesRegex(ChannelError, "exactly one worker"):
            await write_pairing(client, SERVER, {"browser": {}, "workspace": {}}, read_logs=AsyncMock(), version=2)
        client.addons.write_addon_stdin.assert_not_awaited()

    async def test_worker_configuration_waits_for_worker_receipt(self):
        client = SimpleNamespace(addons=SimpleNamespace(write_addon_stdin=AsyncMock()))
        seen = []

        async def send(slug, payload):
            seen.append(json.loads(payload))

        async def read_logs(*args, **kwargs):
            return "NOD_WORKER_PAIRING_COMMITTED " + seen[0]["id"]

        client.addons.write_addon_stdin.side_effect = send
        options = {"remote_enabled": True, "remote_key": "a" * 64, "server_host": "abc-nod-native-preflight"}
        await write_worker(client, "abc_nod_browser_preflight", options, read_logs=read_logs)
        self.assertEqual(seen[0]["options"], options)
        self.assertEqual(seen[0]["version"], 1)

    async def test_worker_channel_rejects_unrelated_addon(self):
        with self.assertRaisesRegex(ChannelError, "worker identity"):
            await write_worker(None, "abc_mosquitto", {}, read_logs=AsyncMock())
