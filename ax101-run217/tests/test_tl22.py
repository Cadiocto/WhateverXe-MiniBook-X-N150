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

    def test_survey_recheck(self):
        from unittest.mock import patch
        import priv
        for snapshot in (live(None,3),live(B,3),live(E,2,started_ns=202),live(E,2,leaving=1)):
            with patch('priv.snapshot',return_value=snapshot),patch('survey.scan') as scan:
                r=priv.perform('scan',dict(survey_run=[2,200]),run=lambda *args: (0,''))
                self.assertEqual(r.get('stage'),'guard')
                self.assertEqual(r['rc'],16)
                scan.assert_not_called()
        with patch('priv.snapshot',return_value=live(E,2)),patch('survey.scan',return_value={'rc':0}) as scan:
            self.assertEqual(priv.perform('scan',dict(survey_run=[2,200]))['rc'],0)
            scan.assert_called_once()

    def test_survey_recheck_worker(self):
        s=self.timeout()
        fn=s.c.call
        sent=[]
        def helper(name,**kw):
            if name=='scan':sent.append(kw.get('survey_run'))
            return fn(name,**kw)
        s.c.call=helper
        s.run('scan')
        self.assertEqual(sent,[[2,200]])

    def test_checking_radio(self):
        s=self.timeout()
        s.s=live(E,2,checking_radio=1)
        s.tick(10);s.run()
        self.assertFalse(manager.ready(s.events[-1][1]))
        self.assertFalse(s.ops('scan'))
        self.assertTrue(s.c.late)
        s.s=live(E,2)
        s.run()
        self.assertEqual(s.events[-1][0],'ready')
        self.assertEqual(s.muts(),['wpa','fresh'])

    def test_blind_receiver(self):
        s=self.timeout()
        s.s=live(E,2,checking_radio=2)
        for i in range(12):
            s.tick(20);s.run()
        self.assertGreaterEqual(len(s.ops('scan')),2)
        self.assertTrue(s.c.fresh(NEW))
        self.assertFalse(manager.ready(s.events[-1][1]))
        self.assertEqual(s.muts(),['wpa','fresh'])

    def test_diagnostics(self):
        import survey,telemetry
        raw='145-3-4-5-6-7-8-9-10-3-2'
        r=survey.health(lambda _:raw,True)
        d=telemetry.clean(dict(event='sample',**r))
        self.assertEqual([d[k] for k in ('probe_reject','home_ok','loss_reason','checking_radio')],[9,10,3,2])
        for bad in (raw[:-1]+'3',raw[:-3]+'4-0',raw+'-1','145-0-0-0-0-0-0'):
            with self.assertRaises(ValueError):survey.health(lambda _:bad,True)

    def test_quiet_and_off(self):
        s=self.timeout(auto=False)
        s.c.visible=False
        for i in range(29):
            s.tick(10);s.run()
        self.assertEqual(len(s.ops('scan')),1)
        s.tick(23);s.run()
        self.assertEqual(len(s.ops('scan')),2)
        s.s=live(E,2,survey={'disabled':True})
        s.run('scan')
        self.assertFalse(any(k=='ready' for k,_,_ in s.events))
        self.assertEqual(len(s.ops('scan')),2)

if __name__=='__main__':
    unittest.main(verbosity=2)
