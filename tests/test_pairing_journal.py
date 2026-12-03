"""Ensure an interrupted pairing can reuse its original credentials."""

import runpy
import unittest
from copy import deepcopy

Journal = runpy.run_path("custom_components/nod/pairing_journal.py")["PairingJournal"]


class Store:
    def __init__(self):
        self.value = None

    async def async_load(self):
        return deepcopy(self.value)

    async def async_save(self, value):
        self.value = deepcopy(value)


class JournalTest(unittest.IsolatedAsyncioTestCase):
    async def test_preserves_each_worker_and_returns_independent_copy(self):
        store = Store()
        journal = Journal(store)
        await journal.save("browser", {"remote_key": "a" * 64})
        await journal.save("workspace", {"remote_key": "b" * 64})
        value = await Journal(store).get("browser")
        value["remote_key"] = "changed"
        self.assertEqual((await journal.get("browser"))["remote_key"], "a" * 64)
        self.assertEqual((await journal.get("workspace"))["remote_key"], "b" * 64)

    async def test_rejects_unrelated_roles(self):
        with self.assertRaises(ValueError):
            await Journal(Store()).save("other", {})
