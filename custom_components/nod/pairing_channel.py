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
    request_id = uuid4().hex
    payload = json.dumps(
        {"version": version, "id": request_id, "pairings": pairings},
        separators=(",", ":"),
    ).encode()
    if len(payload) > 2048:
        raise PairingChannelError("pairing configuration exceeds message limit")
    receipt = re.compile(
        r"(?:^|\s)NOD_PAIRING_(COMMITTED|REJECTED) " + request_id + r"$",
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
