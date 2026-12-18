"""TL22. Sim clocks and helper responses; real Controller, Manager, profiles and proof."""
import unittest,tempfile
from fixtures import Sim,A,B,C,E,row,ap,controller,manager
from test_rc2 import live

NEW=ap(55,'Neighbor')
class ScanLease(unittest.TestCase):
    def timeout(self,n=E,auto=True,refresh=True,manual=False):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        s=Sim(td.name)
        m=s.c
        m.visible=True
        for k,v in [('auto',auto),('external',False),('refresh',refresh)]:
            m.settings.set(k,v)
        if manual:
            s.p.manual(True)
        s.s=live(A)
        m.aps=s.aps
        m.scan_time=0
        m.stale=False
        s.during=lambda:None
        def call(name,**kw):
            before=s.s.get('epoch',0)
            r=s.call(name,**kw)
            if name=='wpa':
                s.s=live(kw['net'],before+1,lease='INIT_REBOOT')
            if name=='fresh':
                if kw['net']==n:
                    s.s=live(n,2,lease='SELECTING',ip=False,route=False,dhcp_recv=0)
                else:
                    s.s=live(kw['net'],s.s['epoch'])
            if name=='scan':
                r.update(source='umac' if s.s.get('net') else 'foreground')
                s.during()
            if name=='leave':
                s.s=live(None,epoch=3,ip=False,route=False,running=False)
            return r
        m.call=call
        s.run('join',n,*(() if n==B else ('validpassword',True)))
        self.assertEqual(s.events[-1][0],'dhcp_timeout')
        self.assertEqual(s.muts(),['wpa','fresh'])
        s.aps=[row(n),row(NEW),row(A)]
        return s

    def test_expired_slot(self):
        s=self.timeout(refresh=False)
        s.tick(61);s.run()
        self.assertIsNone(s.c.late)
        self.assertFalse(s.ops('scan'))
        self.assertFalse(manager.ready(s.events[-1][1]))

    def test_manual_only(self):
        for n in (B,E):
            for auto in (False,True):
                for refresh in (False,True):
                    s=self.timeout(n,auto,refresh)
                    for i in range(18):
                        s.tick(10);s.run('scan')
                        self.assertTrue(s.c.fresh(NEW))
                        self.assertTrue(s.events[-1][1]['unconfirmed'])
                    self.assertEqual(len(s.ops('scan')),18)
                    self.assertEqual(s.muts(),['wpa','fresh'])
                    self.assertIsNone(s.c.late)
                    self.assertNotIn(NEW[1],s.p.all())

    def test_auto_only(self):
        for n in (B,E):
            for auto in (False,True):
                for refresh in (False,True):
                    s=self.timeout(n,auto,refresh)
                    for i in range(18):
                        s.tick(10);s.run()
                        if refresh and i==1:
                            self.assertTrue(s.c.fresh(NEW))
                    scans=len(s.ops('scan'))
                    self.assertTrue(2<=scans<=12 if refresh else scans==0)
                    self.assertEqual(s.ops('wpa'),[n])
                    self.assertFalse(s.ops('renew'))
                    self.assertLessEqual(len(s.ops('fresh')),2)
                    self.assertIsNone(s.c.late)
                    self.assertFalse(any(k=='ready' for k,_,_ in s.events))

    def test_manual_neighbor(self):
        s=self.timeout(refresh=False,auto=False)
        s.tick(180);s.run('scan')
        s.run('join',NEW,'anotherpass',True)
        self.assertEqual(s.ops('wpa'),[E,NEW])
        self.assertEqual(s.events[-1][0],'ready')
        self.assertIsNone(s.c.late)
        self.assertNotIn(E[1],s.p.all())

    def test_late_before_during_after(self):
        for when in ('before','during','after'):
            for t in (8,70,181):
                s=self.timeout(refresh=False)
                s.tick(t)
                def ack():
                    s.s=live(E,2)
                if when=='before':ack()
                if when=='during':s.during=ack
                s.run('scan')
                if when=='after':ack()
                s.run();s.run()
                self.assertEqual(len(s.ops('scan')),1)
                self.assertTrue(s.c.fresh(NEW))
                ready=[e for k,st,e in s.events if k=='ready']
                self.assertEqual(len(ready),1,(when,t))
                self.assertTrue(ready[0]['key_unsaved'])
                self.assertEqual(s.muts(),['wpa','fresh'])
                self.assertIsNone(s.c.late)

    def test_late_cannot_lift_expired_pause(self):
        s=self.timeout(manual=True)
        s.tick(58)
        def end():
            s.tick(8)
            s.s=live(E,2)
        s.during=end
        s.run('scan');s.run()
        self.assertTrue(s.p.manual())
        self.assertIsNone(s.c.late)
        self.assertFalse(any(k=='ready' for k,_,_ in s.events))

    def test_refuse_stale_ack(self):
        s=self.timeout()
        for change in (dict(ack_match=False),dict(dhcp_recv=0),dict(route=False),
                       dict(onlink=False),dict(tentative=True)):
            s.s=live(E,2,**change)
            s.run('scan')
            self.assertTrue(s.c.fresh(NEW))
            self.assertFalse(manager.ready(s.events[-1][1]))
        self.assertFalse(any(k=='ready' for k,_,_ in s.events))
        self.assertEqual(s.muts(),['wpa','fresh'])

    def test_rerun_during_scan(self):
        for result in (live(E,3),live(B,3),live(E,2,started_ns=999)):
            s=self.timeout(auto=False)
            s.tick(90)
            s.during=lambda:setattr(s,'s',result)
            s.run('scan');s.run()
            self.assertEqual(len(s.ops('scan')),1)
            self.assertFalse(s.c.fresh(NEW))
            self.assertIsNone(s.c.late)
            self.assertFalse(any(k=='ready' for k,_,_ in s.events))
            self.assertEqual(s.muts(),['wpa','fresh'])

    def test_radio_loss_in_survey(self):
        s=self.timeout()
        s.during=lambda:setattr(s,'s',live(None,3,ip=False,route=False,running=False))
        s.run('scan')
        self.assertTrue(s.events[-1][1].get('radio_lost'))
        self.assertIsNone(s.c.late)
        self.assertFalse(s.c.fresh(NEW))
        s.during=lambda:None
        s.run()
        self.assertEqual(s.ops('wpa'),[E,A])
        self.assertEqual(s.events[-1][0],'ready')

    def test_cancel_leave(self):
        for action in ('leave','power_off'):
            s=self.timeout()
            s.during=lambda:s.c.submit(action)
            with self.assertRaises(controller.Cancelled):
                s.run('scan')
            self.assertFalse(s.c.scanning or s.c.fresh(NEW))
            self.assertEqual(s.c.pending[0],action)
            if action=='leave':
                s.run('leave')
                s.s=live(E,2)
                s.run()
                self.assertTrue(s.p.manual())
                self.assertIsNone(s.c.late)
                self.assertFalse(any(k=='ready' for k,_,_ in s.events))

    def test_refresh_not_join(self):
        s=self.timeout()
        s.tick(90);s.run('refresh')
        self.assertTrue(s.c.fresh(NEW))
        self.assertEqual(s.muts(),['wpa','fresh'])
        s.run('refresh')
        self.assertEqual(len(s.ops('scan')),1)

    def test_failed_survey_not_authority(self):
        s=self.timeout()
        s.scan_rc=16
        s.run('scan')
        self.assertFalse(s.c.fresh(NEW))
        self.assertTrue(s.c.stale)
        s.scan_rc=0
        s.tick(30);s.run()
        self.assertTrue(s.c.fresh(NEW))
        self.assertEqual(s.muts(),['wpa','fresh'])

if __name__=='__main__':
    unittest.main(verbosity=2)
