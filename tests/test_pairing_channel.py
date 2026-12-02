"""Test receipt matching without a Supervisor or app process."""

import json
import runpy
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiohasupervisor import SupervisorClient
from aiohttp import web
from aiohttp.test_utils import TestServer

channel = runpy.run_path("custom_components/nod/pairing_channel.py")
write_pairing = channel["write_private_pairing"]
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
            return SimpleNamespace(data=f"line\nNOD_PAIRING_COMMITTED {ids[0]}\n")

        client.addons.write_addon_stdin.side_effect = send
        client._client = SimpleNamespace(get=AsyncMock(side_effect=logs))
        await write_pairing(client, SERVER, {})
        client.addons.write_addon_stdin.assert_awaited_once()

    async def test_ignores_receipt_for_another_attempt_and_surfaces_rejection(self):
        client = SimpleNamespace(addons=SimpleNamespace(write_addon_stdin=AsyncMock()))
        receipt_id = "1" * 32
        client._client = SimpleNamespace(get=AsyncMock(side_effect=[
            SimpleNamespace(data="NOD_PAIRING_COMMITTED " + "2" * 32),
            SimpleNamespace(data="NOD_PAIRING_REJECTED " + receipt_id),
        ]))
        with patch.dict(write_pairing.__globals__, uuid4=lambda: SimpleNamespace(hex=receipt_id)):
            with self.assertRaisesRegex(ChannelError, "configuration rejected"):
                await write_pairing(client, SERVER, {})
        self.assertEqual(client._client.get.await_count, 2)

    async def test_invalid_slug_never_reaches_supervisor(self):
        with self.assertRaisesRegex(ChannelError, "invalid server identity"):
            await write_pairing(None, "../nod_native_preflight", {})

    async def test_missing_receipt_transport_fails_before_sending(self):
        send = AsyncMock()
        client = SimpleNamespace(addons=SimpleNamespace(write_addon_stdin=send))
        with self.assertRaisesRegex(ChannelError, "receipt transport is unavailable"):
            await write_pairing(client, SERVER, {})
        send.assert_not_awaited()

    async def test_real_supervisor_client_reads_receipt(self):
        received = []
        calls = []

        async def stdin(request):
            calls.append(("stdin", request.headers.get("Authorization")))
            received.append(json.loads(await request.read()))
            return web.json_response({"result": "ok", "data": {}})

        async def latest(request):
            calls.append(("logs", request.headers.get("Authorization")))
            self.assertEqual(request.query.get("lines"), "100")
            return web.Response(text=f"NOD_PAIRING_COMMITTED {received[0]['id']}\n")

        app = web.Application()
        app.router.add_post(f"/addons/{SERVER}/stdin", stdin)
        app.router.add_get(f"/addons/{SERVER}/logs/latest", latest)
        async with TestServer(app) as server:
            async with SupervisorClient(str(server.make_url("/")), "ci-token") as client:
                self.assertFalse(hasattr(client, "get"))
                await write_pairing(client, SERVER, {})
        self.assertEqual(calls, [
            ("stdin", "Bearer ci-token"),
            ("logs", "Bearer ci-token"),
        ])
        self.assertEqual(len(received), 1)
        self.assertEqual(received[0]["pairings"], {})
