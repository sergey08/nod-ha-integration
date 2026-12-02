"""Send worker settings to Nod Server and confirm durable receipt."""

import asyncio
import json
import re
from uuid import uuid4

from aiohasupervisor import SupervisorError


class PairingChannelError(Exception):
    """Report a channel failure without including private configuration."""


async def write_private_pairing(supervisor, slug, pairings, *, read_logs=None, version=1):
    """Submit one configuration and await its matching receipt."""
    if not re.fullmatch(r"[a-z0-9]+_nod_native_preflight", slug):
        raise PairingChannelError("invalid server identity")
    if not callable(read_logs):
        raise PairingChannelError("pairing receipt transport is unavailable")
    if version not in (1, 2):
        raise PairingChannelError("unsupported pairing message version")
    if version == 2 and len(pairings) != 1:
        raise PairingChannelError("expected exactly one worker")
    return await _send_and_confirm(
        supervisor, slug, {"version": version, "pairings": pairings},
        "NOD_PAIRING", read_logs,
    )


async def write_private_worker(supervisor, slug, options, *, read_logs=None):
    """Update an isolated worker and verify its private settings were saved."""
    if not re.fullmatch(r"[a-z0-9]+_nod_(browser|workspace)_preflight", slug):
        raise PairingChannelError("invalid worker identity")
    if not callable(read_logs):
        raise PairingChannelError("pairing receipt transport is unavailable")
    return await _send_and_confirm(
        supervisor, slug, {"version": 1, "options": options},
        "NOD_WORKER_PAIRING", read_logs,
    )


async def _send_and_confirm(supervisor, slug, message, marker, read_logs):
    request_id = uuid4().hex
    payload = json.dumps(
        {**message, "id": request_id}, separators=(",", ":")
    ).encode()
    if len(payload) > 2048:
        raise PairingChannelError("pairing configuration exceeds message limit")
    receipt = re.compile(
        r"(?:^|\s)" + marker + r"_(COMMITTED|REJECTED) " + request_id + r"$",
        re.MULTILINE,
    )

    try:
        # A Supervisor timeout may arrive after delivery. Poll for the receipt
        # rather than sending the configuration twice.
        try:
            async with asyncio.timeout(6):
                await supervisor.addons.write_addon_stdin(slug, payload)
        except (SupervisorError, TimeoutError):
            pass

        async with asyncio.timeout(12):
            while True:
                logs = await read_logs(
                    f"/addons/{slug}/logs/latest", params={"lines": "100"}
                )
                match = receipt.search(logs)
                if match:
                    if match[1] == "COMMITTED":
                        return
                    raise PairingChannelError("pairing configuration rejected")
                await asyncio.sleep(0.25)
    except (TimeoutError, SupervisorError):
        raise PairingChannelError("pairing persistence could not be verified") from None
