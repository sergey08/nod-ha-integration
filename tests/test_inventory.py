"""Verify discovery against the installed Supervisor inventory."""

import runpy
import unittest

installed_servers = runpy.run_path(
    "custom_components/nod/inventory.py"
)["installed_servers"]


class InventoryTest(unittest.TestCase):
    def test_lists_only_installed_servers(self):
        apps = [
            {"slug": "two_nod_native_preflight", "state": "stopped"},
            {"slug": "one_nod_browser_preflight"},
            {"slug": "two_nod_workspace_preflight"},
            {"slug": "one_nod_native_preflight", "state": "started"},
            {"slug": "three_nod_native_preflight_beta"},
            {"slug": "_nod_native_preflight"},
        ]
        self.assertEqual(
            installed_servers(apps),
            ["one_nod_native_preflight", "two_nod_native_preflight"],
        )

    def test_no_server_in_a_workers_only_installation(self):
        self.assertEqual(installed_servers([{"slug": "one_nod_browser_preflight"}]), [])
