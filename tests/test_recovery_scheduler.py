"""Exercise scheduling, concurrency and shutdown of automatic recovery."""
import asyncio
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

ROOT = Path(__file__).parents[1] / 'custom_components/nod'

class FakeStore:
    def __init__(self, *args, **kwargs): pass

class FakeEntry:
    data = {'prefix':'abc'}
    entry_id = 'entry'
    def __init__(self): self.callbacks=[]
    def async_on_unload(self, callback): self.callbacks.append(callback)

class FakeHass:
    def __init__(self): self.data={}; self.tasks=[]
    def async_create_task(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.append(task)
        return task

class SchedulerTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.scheduled=[]
        self.removed=[]
        self.package='nod_scheduler_test'
        self.modules={}
        def module(name):
            value=types.ModuleType(name)
            self.modules[name]=value
            return value
        for name in ['homeassistant','homeassistant.components','homeassistant.components.hassio',
                     'homeassistant.components.hassio.const','homeassistant.components.hassio.handler',
                     'homeassistant.core','homeassistant.helpers','homeassistant.helpers.event',
                     'homeassistant.helpers.storage',self.package]: module(name)
        self.modules[self.package].__path__=[str(ROOT)]
        handler=self.modules['homeassistant.components.hassio.handler']
        handler.HassioAPIError=type('HassioAPIError',(Exception,),{})
        handler.get_supervisor_client=lambda hass: types.SimpleNamespace(addons=object())
        self.modules['homeassistant.core'].callback=lambda fn:fn
        def interval(hass, fn, duration):
            self.scheduled.append(fn)
            return lambda:self.removed.append(True)
        self.modules['homeassistant.helpers.event'].async_track_time_interval=interval
        self.modules['homeassistant.helpers.storage'].Store=FakeStore
        migration=module(self.package+'.migration_recovery')
        migration.recover_pending=AsyncMock()
        self.recover=migration.recover_pending
        module(self.package+'.pairing_channel').PairingChannelError=type('PairingChannelError',(Exception,),{})
        module(self.package+'.pairing_journal').PairingJournal=lambda store:store
        module(self.package+'.pairing_supervisor').activate_worker=AsyncMock()
        module(self.package+'.pairing_transport').supervisor_passthrough=lambda *args:None
        self.patch=patch.dict(sys.modules,self.modules)
        self.patch.start()
        spec=importlib.util.spec_from_file_location(self.package+'.recovery_scheduler', ROOT/'recovery_scheduler.py')
        self.scheduler=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.scheduler)

    async def asyncTearDown(self): self.patch.stop()

    async def test_no_overlapping_tasks_and_cancel_on_unload(self):
        gate=asyncio.Event()
        async def running(*args): await gate.wait()
        self.recover.side_effect=running
        hass, entry=FakeHass(), FakeEntry()
        self.scheduler.async_setup_recovery(hass,entry)
        await asyncio.sleep(0)
        self.scheduled[0](None)
        self.assertEqual(len(hass.tasks),1)
        self.assertFalse(hass.tasks[0].done())
        for callback in entry.callbacks: callback()
        await asyncio.gather(*hass.tasks,return_exceptions=True)
        self.assertTrue(hass.tasks[0].cancelled())
        self.assertEqual(self.removed,[True])

    async def test_error_does_not_expose_exception_or_prevent_retry(self):
        self.recover.side_effect=[ValueError('secret-not-for-logs'),None]
        hass, entry=FakeHass(), FakeEntry()
        with self.assertLogs(self.scheduler._LOGGER,level='WARNING') as logs:
            self.scheduler.async_setup_recovery(hass,entry)
            await asyncio.gather(*hass.tasks)
        self.assertNotIn('secret-not-for-logs',' '.join(logs.output))
        self.scheduled[0](None)
        await asyncio.gather(*hass.tasks)
        self.assertEqual(self.recover.await_count,2)
        for callback in entry.callbacks: callback()
