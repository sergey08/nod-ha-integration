"""Apply Nod worker pairing through the Home Assistant Supervisor client."""

from aiohasupervisor import SupervisorError
from aiohasupervisor.models.addons import AddonsOptions

from .inventory import ROLES as APP_ROLES
from .pairing import ROLES, plan_pairing
from .pairing_channel import PairingChannelError, write_private_pairing, write_private_worker

SUPERVISOR_ERRORS = (SupervisorError, TimeoutError)


class PairingError(Exception):
    """Report a translated error without exposing application options."""


async def available_workers(addons, prefix):
    """Find installed workers belonging to the configured catalog."""
    installed = {app.slug for app in await addons.list()}
    return [
        role for role, (suffix, *_) in ROLES.items()
        if f"{prefix}_{suffix}" in installed
    ]


async def _apply_runtime(addons, app, restart):
    if app.state == "started":
        if restart:
            await addons.restart_addon(app.slug)
    else:
        await addons.start_addon(app.slug)
    if (await addons.addon_info(app.slug)).state != "started":
        raise PairingError("startup_failed")


def _managed_pairings(options):
    """Translate the existing Supervisor options to the private format."""
    pairings = {}
    for role, (_, enabled, host, key) in ROLES.items():
        is_enabled = options.get(enabled, False)
        address = options.get(host)
        credential = options.get(key)
        if is_enabled or (address and credential):
            pairings[role] = {"enabled": is_enabled, "host": address, "key": credential}
    return pairings


async def activate_worker(addons, prefix, role, *, supervisor=None, read_logs=None, journal=None):
    """Configure one installed worker and restore previous options on failure."""
    server_slug = f"{prefix}_{APP_ROLES['Server']}"
    worker_slug = f"{prefix}_{ROLES[role][0]}"
    installed = {app.slug for app in await addons.list()}
    if not {server_slug, worker_slug} <= installed:
        raise PairingError("apps_missing")
    server = await addons.addon_info(server_slug)
    worker = await addons.addon_info(worker_slug)
    if not worker.protected:
        raise PairingError("worker_unprotected")
    if any(app.state not in ("started", "stopped") for app in (server, worker)):
        raise PairingError("apps_busy")

    # A server with no worker fields uses the private, per-worker protocol.
    private_only = server.schema is not None and not any(
        field.get("name") in {item for _, enabled, host, key in ROLES.values() for item in (enabled, host, key)}
        for field in server.schema
    )
    if private_only:
        if supervisor is None or not server.stdin or server.state != "started":
            raise PairingError("apps_busy")
        return await _activate_private_worker(
            addons, supervisor, read_logs, server, worker, prefix, role, installed, journal
        )

    try:
        server_patch, worker_patch = plan_pairing(
            prefix, role, installed, server.options, worker.options
        )
    except ValueError:
        raise PairingError("credential_conflict") from None

    changes = [
        (worker, worker.options | worker_patch),
        (server, server.options | server_patch),
    ]
    for app, config in changes:
        if config != app.options:
            validation = await addons.addon_config_validate(app.slug, config)
            if not validation.valid:
                raise PairingError("invalid_options")

    # During migration the existing Supervisor options remain available for
    # fallback and for restoring the previous private configuration.
    use_private = supervisor is not None and server.stdin
    if use_private and server.state != "started":
        raise PairingError("apps_busy")
    attempted_private = False
    writes = []
    runtime = []
    try:
        for app, config in changes:
            if config == app.options:
                continue
            if (await addons.addon_info(app.slug)).options != app.options:
                raise PairingError("apps_busy")
            # A timed-out request may have been applied by Supervisor.
            writes.append((app, config))
            await addons.set_addon_options(app.slug, AddonsOptions(config=config))

        if use_private:
            attempted_private = True
            await write_private_pairing(
                supervisor, server_slug, _managed_pairings(changes[1][1]),
                read_logs=read_logs,
            )

        for app, config in changes:
            if app.state != "started" or config != app.options:
                runtime.append(app)
                await _apply_runtime(addons, app, config != app.options)
    except (*SUPERVISOR_ERRORS, PairingError, PairingChannelError):
        private_recovered = True
        if attempted_private:
            try:
                await write_private_pairing(
                    supervisor, server_slug, _managed_pairings(server.options),
                    read_logs=read_logs,
                )
            except PairingChannelError:
                private_recovered = False
        recovered = await _restore(addons, writes, runtime)
        reason = "rolled_back" if recovered and private_recovered else "recovery_required"
        raise PairingError(reason) from None


async def _restore(addons, writes, runtime):
    """Restore both snapshots and initial running states where safe."""
    failed = set()
    for app, attempted in reversed(writes):
        try:
            current = (await addons.addon_info(app.slug)).options
            if current == app.options:
                continue
            if current != attempted:
                failed.add(app.slug)
                continue
            await addons.set_addon_options(
                app.slug, AddonsOptions(config=app.options)
            )
        except SUPERVISOR_ERRORS:
            failed.add(app.slug)

    for app in runtime:
        if app.slug in failed:
            continue
        try:
            current = await addons.addon_info(app.slug)
            if app.state == "started":
                await _apply_runtime(addons, current, restart=True)
            elif current.state == "started":
                await addons.stop_addon(app.slug)
        except (*SUPERVISOR_ERRORS, PairingError):
            failed.add(app.slug)
    return not failed


async def _activate_private_worker(addons, supervisor, read_logs, server, worker, prefix, role, installed, journal):
    """Update a single worker without reading the server's private keys."""
    _, enabled, host, key = ROLES[role]
    worker_private = worker.schema is not None and not any(
        field.get("name") == "remote_key" for field in worker.schema
    )
    if worker_private and (journal is None or not worker.stdin):
        raise PairingError("recovery_required")
    stored = await journal.get(role) if journal else None
    # Supervisor keeps removed legacy fields in app-info. Recover the old
    # server key if the worker has no surviving copy, instead of rotating it.
    old_key = (
        worker.options.get("remote_key")
        or (stored or {}).get("remote_key")
        or server.options.get(key)
        or ""
    )
    worker_options = worker.options | (stored or {})
    if old_key and not worker_options.get("remote_key"):
        worker_options["remote_key"] = old_key
    synthetic_server = {key: old_key} if old_key else {}
    try:
        server_patch, worker_patch = plan_pairing(
            prefix, role, installed, synthetic_server, worker_options
        )
    except ValueError:
        raise PairingError("credential_conflict") from None

    config = worker.options | worker_patch
    if not worker_private:
        validation = await addons.addon_config_validate(worker.slug, config)
        if not validation.valid:
            raise PairingError("invalid_options")
    pairing = {
        role: {
            "enabled": True,
            "host": server_patch[host],
            "key": server_patch[key],
        }
    }
    changed = config != worker.options
    if journal:
        await journal.save(role, worker_patch)
    try:
        if (await addons.addon_info(worker.slug)).options != worker.options:
            raise PairingError("apps_busy")
        if changed and not worker_private:
            await addons.set_addon_options(worker.slug, AddonsOptions(config=config))
        private_worker = worker.stdin
        if private_worker:
            if worker.state != "started":
                await _apply_runtime(addons, worker, restart=False)
            await write_private_worker(
                supervisor, worker.slug, worker_patch, read_logs=read_logs
            )
        await write_private_pairing(
            supervisor, server.slug, pairing, read_logs=read_logs, version=2
        )
        await _apply_runtime(addons, worker, restart=changed or private_worker)
        await _apply_runtime(addons, server, restart=True)
    except (*SUPERVISOR_ERRORS, PairingError, PairingChannelError):
        # Without a read-back channel the previous private state is unknown.
        # Keep the new worker options so a retry can reconcile the same key.
        raise PairingError("recovery_required") from None
