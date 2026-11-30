"""Select components belonging to the configured Nod repository."""
ROLES = {"Server": "nod_native_preflight", "Browser": "nod_browser_preflight", "Workspace": "nod_workspace_preflight"}

def installed_servers(apps):
    """Return installed server slugs from Supervisor's installed app inventory."""
    suffix = "_" + ROLES["Server"]
    return sorted(
        slug for app in apps if (slug := app["slug"]).endswith(suffix) and slug != suffix
    )
