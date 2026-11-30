"""Pure pairing planner; no Supervisor writes or secret logging."""
import re
import secrets

ROLES = {
    "browser": ("nod_browser_preflight", "browser_enabled", "browser_host", "browser_key"),
    "workspace": ("nod_workspace_preflight", "workspace_runtime_enabled", "workspace_host", "workspace_key"),
}


def plan_pairing(prefix, role, installed, server_options, worker_options):
    """Preserve valid existing pairs; refuse conflicting or partial credentials."""
    if not re.fullmatch(r"[a-z0-9]+", prefix):
        raise ValueError("Invalid repository prefix")
    suffix, enabled, host, key = ROLES[role]
    server = prefix + "_nod_native_preflight"
    worker = prefix + "_" + suffix
    if not {server, worker}.issubset(installed):
        raise ValueError("Matching applications must be installed")
    left = server_options.get(key) or ""
    right = worker_options.get("remote_key") or ""
    if left or right:
        if left != right or not re.fullmatch(r"[0-9a-fA-F]{64}", left):
            raise ValueError("Existing credentials require manual reconciliation")
        psk = left
    else:
        psk = secrets.token_hex(32)
    other = "workspace_key" if role == "browser" else "browser_key"
    if psk in (server_options.get(other), server_options.get("https_access_token")):
        raise ValueError("Credentials must be independent")
    server_patch = {enabled: True, host: worker.replace("_", "-"), key: psk}
    worker_patch = {"remote_enabled": True, "server_host": server.replace("_", "-"), "remote_key": psk}
    if role == "workspace":
        worker_patch["command_enabled"] = True
    return server_patch, worker_patch
