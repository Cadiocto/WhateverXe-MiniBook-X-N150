"""Attached UMAC while the lease is unresolved. Real serial decision path."""
import tempfile,unittest
from unittest.mock import patch
from test_rc5 import A,B,C,D,Bench,port,row,manager
from fixtures import ap

LATER=ap(83,'Added')

class Survey(Bench):
    def call(self,name,**kw):
        r=super().call(name,**kw)
        if name=='scan':
            r.update(source='umac' if self.s.get('net') else 'foreground',age_ms=0)
        return r

class Scanning(unittest.TestCase):
    def make(self,rejected=False):
        h=tempfile.TemporaryDirectory()
        self.addCleanup(h.cleanup)
        gate=patch('reach.threading.Thread.start')
        gate.start()
        self.addCleanup(gate.stop)
        b=Survey(h.name)
        b.c.settings.set('auto',False)
        b.c.settings.set('external',False)
        b.c.settings.set('refresh',True)
        b.c.visible=True
        b.delay=15000
        if rejected:
            b.c.call=lambda name,**kw: (dict(rc=16,stage='guard') if name=='wpa'
                                        else b.call(name,**kw))
        b.run('join',B)
        self.assertEqual(b.events[-1][0],'source_failed' if rejected else 'dhcp_timeout')
        b.tick(85)
        b.c.scan_due=0
        return b

    def test_resume_and_cadence(self):
        for rejected in (False,True):
            b=self.make(rejected)
            old=list(b.steps)
            b.c.settings.set('refresh',False)
            b.run()
            self.assertFalse(b.ops('scan'))
            b.run('scan')
            self.assertEqual(len(b.ops('scan')),1)
            b.run('preference','refresh',True)
            b.aps=list(b.aps)+[row(LATER)]
            b.run()
            self.assertTrue(b.c.fresh(LATER))
            b.aps=[row(C)]
            b.tick(15.9)
            b.run()
            self.assertEqual(len(b.ops('scan')),2)
            b.tick(.2)
            b.run()
            self.assertFalse(b.c.fresh(LATER))
            self.assertEqual(len(b.ops('scan')),3)
            self.assertEqual(b.steps,old)

    def test_restart_no_retry(self):
        b=self.make()
        b.c.close()
        b.new()
        b.c.visible=False
        b.run()
        b.tick(299)
        b.run()
        self.assertEqual(len(b.ops('scan')),1)
        b.tick(2)
        b.run()
        self.assertEqual(len(b.ops('scan')),2)
        self.assertEqual(b.steps,['drop','wpa','cache','start'])

    def test_incompatible(self):
        for k,v in [('fw_hold',True),('fw_dead',True),('checking_radio',1),
                    ('port_valid',False),('leaving',True),('managed',True)]:
            b=self.make()
            b.s[k]=v
            b.run()
            b.run('scan')
            self.assertFalse(b.ops('scan'),k)
            self.assertEqual(b.steps.count('start'),1,k)

    def test_ack_or_loss_during_umac(self):
        for outcome in ('ack','loss','different'):
            b=self.make()
            def call(name,**kw):
                r=b.call(name,**kw)
                if name=='scan':
                    self.assertEqual(kw['survey_run'],[2,200])
                    if outcome=='ack':
                        b.ack_at=b.t
                    else:
                        b.s=port(None if outcome=='loss' else B,3)
                return r
            b.c.call=call
            b.run()
            self.assertEqual(len(b.ops('scan')),1)
            self.assertEqual(b.ops('wpa'),[B])
            self.assertEqual(b.c.stale,outcome!='ack')
            self.assertEqual(manager.ready(b.events[-1][1]),outcome=='ack')
            self.assertEqual(b.steps.count('start'),1)
            if outcome=='loss':self.assertEqual(b.c.scan_due,0)

if __name__=='__main__':unittest.main(verbosity=2)
