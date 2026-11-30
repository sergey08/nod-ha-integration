"""Apply Nod worker pairing through the Home Assistant Supervisor client."""

from aiohasupervisor import SupervisorError
from aiohasupervisor.models.addons import AddonsOptions

from .inventory import ROLES as APP_ROLES
from .pairing import ROLES, plan_pairing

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


async def activate_worker(addons, prefix, role):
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

        for app, config in changes:
            if app.state != "started" or config != app.options:
                runtime.append(app)
                await _apply_runtime(addons, app, config != app.options)
    except (*SUPERVISOR_ERRORS, PairingError):
        recovered = await _restore(addons, writes, runtime)
        raise PairingError("rolled_back" if recovered else "recovery_required") from None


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
