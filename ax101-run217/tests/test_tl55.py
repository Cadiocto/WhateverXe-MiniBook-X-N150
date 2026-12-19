"""First BOUND, actual Manager, status, storage and clock."""
import tempfile,unittest
from unittest.mock import patch
from test_rc5 import A,B,C,port,manager
from test_tl54 import Survey

class Lease(unittest.TestCase):
    def make(self,pending=True):
        h=tempfile.TemporaryDirectory()
        self.addCleanup(h.cleanup)
        gate=patch('reach.threading.Thread.start')
        gate.start()
        self.addCleanup(gate.stop)
        b=Survey(h.name)
        b.c.settings.set('auto',False)
        b.c.settings.set('external',False)
        if pending:
            b.delay=10000
            b.run('join',B)
            self.assertEqual(b.s['lease'],'SELECTING')
        return b

    def result(self,b,phase):
        self.assertEqual(b.events[-1][0],phase)
        self.assertEqual([x['phase'] for k,x in b.logs if k=='renew_result'][-1],phase)
        self.assertNotEqual(b.events[-1][-1].get('internet'),'internet')

    def test_direct_or_delayed_no_prebound(self):
        for delay in (0,2,10):
            b=self.make()
            b.delay=delay
            start=b.t
            b.run('renew')
            self.result(b,'renewed')
            self.assertLessEqual(b.t-start,delay+.5)
            self.assertTrue(b.c.pending_lease['confirmed'])
            self.assertTrue(manager.ready(b.events[-1][1]))

    def test_no_proof(self):
        for changes in (dict(ack_match=False),dict(route=False),dict(ack_id=''),dict(onlink=False),
                        dict(ip=False),dict(tentative=True),dict(dhcp_sent=0),dict(dhcp_recv=0)):
            b=self.make()
            now=b.now
            def snapshot(*a):
                s=now(*a)
                if s['lease']=='BOUND':s.update(changes)
                return s
            b.now=snapshot
            b.delay=0
            b.run('renew')
            self.result(b,'renew_failed')
            self.assertFalse(manager.ready(b.events[-1][1]),changes)

    def test_existing_ack_unchanged(self):
        b=self.make(False)
        b.c.call=lambda name,**kw: dict(rc=0) if name=='renew' else b.call(name,**kw)
        b.run('renew')
        self.result(b,'lease_retained')

    def test_error_no_bound(self):
        b=self.make()
        b.c.call=lambda name,**kw: dict(rc=16,stage='start') if name=='fresh' else b.call(name,**kw)
        b.run('renew')
        self.result(b,'renew_failed')
        self.assertFalse(manager.ready(b.events[-1][1]))

    def test_first_after_deadline(self):
        b=self.make()
        b.delay=16
        b.run('renew')
        self.result(b,'renew_failed')
        b.tick(5)
        b.run()
        self.assertTrue(manager.ready(b.events[-1][1]))
        self.assertNotIn('lease_retained',[e[0] for e in b.events])
        self.assertEqual(b.steps.count('start'),2)

    def test_generation_or_control_lost(self):
        for change in (dict(epoch=3),dict(net=C),dict(managed=True),dict(started_ns=410)):
            b=self.make()
            b.delay=1
            b.schedule=[(b.t+1,change)]
            b.run('renew')
            self.assertIn(b.events[-1][0],('lost','renew_failed','conflict'))
            self.assertNotEqual(b.events[-1][-1].get('internet'),'internet')

if __name__=='__main__':unittest.main(verbosity=2)
