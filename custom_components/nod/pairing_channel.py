"""Send worker settings to Nod Server and confirm durable receipt."""

import asyncio
import json
import re
from uuid import uuid4

from aiohasupervisor import SupervisorError
from aiohasupervisor.const import ResponseType


class PairingChannelError(Exception):
    """Report a channel failure without including private configuration."""


async def write_private_pairing(supervisor, slug, pairings):
    """Submit one configuration and await its matching receipt."""
    if not re.fullmatch(r"[a-z0-9]+_nod_native_preflight", slug):
        raise PairingChannelError("invalid server identity")
    request_id = uuid4().hex
    payload = json.dumps(
        {"version": 1, "id": request_id, "pairings": pairings},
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
                logs = await supervisor.get(
                    f"addons/{slug}/logs/latest",
                    params={"lines": "100"},
                    response_type=ResponseType.TEXT,
                )
                match = receipt.search(logs.data)
                if match:
                    if match[1] == "COMMITTED":
                        return
                    raise PairingChannelError("pairing configuration rejected")
                await asyncio.sleep(0.25)
    except (TimeoutError, SupervisorError):
        raise PairingChannelError("pairing persistence could not be verified") from None
