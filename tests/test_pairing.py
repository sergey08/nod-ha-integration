import runpy
import unittest

plan = runpy.run_path("custom_components/nod/pairing.py")["plan_pairing"]


class PairingTest(unittest.TestCase):
    def setUp(self):
        self.apps = {"abc_nod_native_preflight", "abc_nod_browser_preflight", "abc_nod_workspace_preflight"}

    def test_new_pair(self):
        s, w = plan("abc", "browser", self.apps, {}, {})
        self.assertEqual(s["browser_key"], w["remote_key"])
        self.assertRegex(w["remote_key"], r"^[0-9a-f]{64}$")
        self.assertEqual(w["server_host"], "abc-nod-native-preflight")

    def test_preserve_existing(self):
        key = "a" * 64
        s, w = plan("abc", "browser", self.apps, {"browser_key": key}, {"remote_key": key})
        self.assertEqual(s["browser_key"], key)

    def test_conflict(self):
        with self.assertRaises(ValueError):
            plan("abc", "browser", self.apps, {"browser_key": "a" * 64}, {})

    def test_wrong_repository(self):
        with self.assertRaises(ValueError):
            plan("abc", "browser", {"abc_nod_native_preflight", "def_nod_browser_preflight"}, {}, {})

    def test_workspace_opt_in(self):
        s, w = plan("abc", "workspace", self.apps, {}, {})
        self.assertTrue(w["command_enabled"])
        self.assertTrue(s["workspace_runtime_enabled"])

    def test_reused_key(self):
        key = "a" * 64
        with self.assertRaises(ValueError):
            plan("abc", "browser", self.apps, {"browser_key": key, "workspace_key": key}, {"remote_key": key})
