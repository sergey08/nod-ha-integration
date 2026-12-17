"""Recover previously enabled workers after a legacy Server upgrade."""

import re

ROLE_FIELDS = {
    "browser": ("nod_browser_preflight", "browser_enabled", "browser_host", "browser_key"),
    "workspace": ("nod_workspace_preflight", "workspace_runtime_enabled", "workspace_host", "workspace_key"),
}
PENDING = "NOD_PAIRING_MIGRATION_PENDING"
READY = "NOD_PAIRING_MIGRATION_READY"


class MigrationRecoveryError(Exception):
    """Recovery cannot safely proceed with the available information."""


def pending_migration(logs):
    """Recognise the latest start marker, ignoring stale earlier starts."""
    return logs.rfind(PENDING) > logs.rfind(READY)


def legacy_plan(prefix, server, workers):
    """Select only previously enabled, installed, matching protected workers."""
    if not re.fullmatch(r"[a-z0-9]+", prefix):
        raise MigrationRecoveryError("invalid_prefix")
    plan, keys = [], set()
    options = server.options
    for role, (suffix, enabled, host, key_field) in ROLE_FIELDS.items():
        if options.get(enabled) is not True:
            continue
        worker = workers.get(f"{prefix}_{suffix}")
        if worker is None:
            # A user may have uninstalled an optional worker; never install it.
            continue
        key = options.get(key_field)
        if (not worker.protected or not isinstance(key, str)
                or not re.fullmatch(r"[a-fA-F0-9]{64}", key)
                or options.get(host) != f"{prefix}-nod-{role}-preflight"):
            raise MigrationRecoveryError("legacy_settings_invalid")
        other_key = worker.options.get("remote_key")
        if other_key and (not isinstance(other_key, str) or other_key.lower() != key.lower()):
            raise MigrationRecoveryError("credential_conflict")
        if key.lower() in keys:
            raise MigrationRecoveryError("credential_conflict")
        keys.add(key.lower())
        plan.append(role)
    return plan


def _checkpoint_pending(state):
    """Validate a durable checkpoint and return its pending roles."""
    if (not isinstance(state, dict) or state.get("version") != 1
            or not isinstance(state.get("pending"), list)
            or any(not isinstance(role, str) or role not in ROLE_FIELDS for role in state["pending"])
            or len(set(state["pending"])) != len(state["pending"])):
        raise MigrationRecoveryError("invalid_checkpoint")
    return list(state["pending"])


async def pending_plan(addons, prefix, store, read_logs):
    """Return pending legacy roles without changing apps or storage.

    Read-only detection for the repair issue: it only reads the durable
    checkpoint, app inventory and, when no checkpoint exists yet, the
    Server log marker. Nothing is written, paired or restarted here.
    """
    state = await store.async_load()
    if state is not None:
        return _checkpoint_pending(state)
    server_slug = f"{prefix}_nod_native_preflight"
    server = await addons.addon_info(server_slug)
    if server.state != "started" or not server.stdin:
        return []
    logs = await read_logs(f"/addons/{server_slug}/logs/latest", params={"lines": "500"})
    if not pending_migration(logs):
        return []
    installed = {app.slug for app in await addons.list()}
    workers = {}
    for suffix, *_ in ROLE_FIELDS.values():
        slug = f"{prefix}_{suffix}"
        if slug in installed:
            workers[slug] = await addons.addon_info(slug)
    return legacy_plan(prefix, server, workers)


async def recover_pending(addons, prefix, store, read_logs, activate):
    """Checkpoint the queue before changing apps, then retry safely after interruption.

    Call only after the user confirms the repair flow, while holding the
    same per-server lock used by manual activation. App and pairing
    operations themselves enforce the remaining runtime checks.
    """
    state = await store.async_load()
    server_slug = f"{prefix}_nod_native_preflight"
    server = await addons.addon_info(server_slug)
    if server.state != "started" or not server.stdin:
        return
    if state is None:
        plan = await pending_plan(addons, prefix, store, read_logs)
        if not plan:
            return
        state = {"version": 1, "pending": plan}
        await store.async_save(state)
    _checkpoint_pending(state)
    for role in list(state["pending"]):
        # Revalidate immediately before each change, including after a retry.
        suffix = ROLE_FIELDS[role][0]
        slug = f"{prefix}_{suffix}"
        if slug not in {app.slug for app in await addons.list()}:
            state = {"version": 1, "pending": [item for item in state["pending"] if item != role]}
            await store.async_save(state)
            continue
        worker = await addons.addon_info(slug)
        server = await addons.addon_info(server_slug)
        # Do not start a component the user has left stopped.
        if worker.state != "started":
            continue
        approved = legacy_plan(prefix, server, {worker.slug: worker})
        if role not in approved:
            raise MigrationRecoveryError("legacy_settings_changed")
        await activate(role)
        state = {"version": 1, "pending": [item for item in state["pending"] if item != role]}
        await store.async_save(state)
    if not state["pending"]:
        await store.async_remove()
