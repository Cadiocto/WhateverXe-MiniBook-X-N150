"""Interactive join recovery, production Manager, isolated profiles + scripted helper."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fixtures import Sim,A,B,C,D,E,state,row,ap,controller

class Recovery(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.s=Sim(Path(td.name))
    def reject(self,n=A,*args):
        s=self.s
        s.run('scan')
        s.rejected=[n]
        s.run('join',n,*args)
        self.assertEqual(s.events[-1][0],'auth_timeout')
        s.rejected=[]
    def test_profile_vanished_before_click_thread(self):
        from threading import Event
        s=self.s
        s.run('scan')
        self.assertIn(A[1],s.events[-1][2]['profiles'])
        s.p.forget(A)
        done=Event()
        def notice(g,k,st,detail):
            s.events.append((k,st,detail))
            if k=='failed':
                done.set()
        c=s.c
        c.notify=notice
        c.submit('join',A)
        c.thread.start()
        try:
            self.assertTrue(done.wait(2))
        finally:
            c.close()
            c.thread.join(2)
        self.assertFalse(c.thread.is_alive())
        self.assertEqual(s.muts(),[])
        self.assertTrue(c.blocked)
        self.assertEqual(s.events[-1][2].get('join_pause'),'failed')
    def test_return_without_user_action(self):
        s=self.s
        self.reject()
        self.assertEqual(s.events[-1][2]['join_pause'],'retry')
        self.assertTrue(s.c.blocked)
        for i in range(11):
            s.tick(1);s.run()
        self.assertEqual(s.muts(),['wpa'])
        s.aps=[]
        s.tick(1);s.run()
        self.assertIsNone(s.s['net'])
        self.assertFalse(s.c.blocked)
        s.aps=[row(A)]
        s.tick(25);s.run()
        self.assertEqual(s.s['net'],A)
        self.assertEqual(s.muts(),['wpa','wpa'])
        self.assertIsNone(s.events[-1][2]['join_pause'])
        self.assertFalse(s.p.manual())
    def test_auto_on_releases_only_join_block(self):
        s=self.s
        self.reject()
        s.run('preference','notify',False)
        self.assertTrue(s.c.blocked)
        s.run('preference','auto',False)
        s.run('preference','auto',True)
        self.assertFalse(s.c.blocked)
        s.run()
        self.assertEqual(s.s['net'],A)
    def test_no_blind_retry_and_no_roaming(self):
        s=self.s
        self.reject()
        s.aps=[row(ap(1,A[0],'none')),row(ap(9,A[0])),row(ap(1,'Other')),row(D)]
        for i in range(3):
            s.tick(30);s.run()
        self.assertEqual(s.muts(),['wpa'])
        s.aps=[row(B)]
        s.scan_rc=1
        s.tick(30);s.run()
        self.assertEqual(s.muts(),['wpa'])
        s.scan_rc=0
        s.tick(30);s.run()
        self.assertEqual(s.s['net'],B)
        s.aps=[row(A,'excellent'),row(B,'weak')]
        for i in range(10):
            s.tick(30);s.run()
        self.assertEqual(s.ops('wpa'),[A,B])
        self.assertEqual(s.muts(),['wpa','wpa'])
    def test_bounded_retries(self):
        s=self.s
        s.aps=[row(A)]
        self.reject()
        s.rejected=[A]
        for i in range(50):
            s.tick(4);s.run()
        self.assertEqual(s.ops('wpa'),[A]*4)
        self.assertEqual([x['delay'] for e,x in s.logs if e=='cooldown'],[12,40,300])
    def test_auto_disabled_no_mutations(self):
        s=self.s
        self.reject()
        s.run('preference','auto',False)
        for i in range(20):
            s.tick(60);s.run()
        self.assertEqual(s.muts(),['wpa'])
        s.run('preference','auto',True);s.run()
        self.assertEqual(s.s['net'],A)
    def test_profile_disabled_while_waiting(self):
        s=self.s
        self.reject()
        s.run('profile',A,False,9)
        s.aps=[row(A)]
        s.tick(90);s.run()
        self.assertEqual(s.ops('wpa'),[A])
        self.assertIsNone(s.s['net'])
    def test_intent_survives_failed_join_restart_and_power(self):
        s=self.s
        s.run('leave')
        self.reject()
        self.assertTrue(s.p.manual())
        self.assertTrue(s.events[-1][2]['manual'])
        for i in range(2):
            s.run('preference','auto',False);s.run('preference','auto',True)
            s.run('power_off');s.run('power_on')
            s.new()
            for j in range(10):
                s.tick(90);s.run()
            self.assertTrue(s.p.manual())
            self.assertIsNone(s.s['net'])
        self.assertEqual(s.ops('wpa'),[A])
        s.run('resume')
        self.assertFalse(s.p.manual())
        self.assertEqual(s.s['net'],A)
    def test_leave_overrides_retry(self):
        s=self.s
        self.reject()
        s.run('leave')
        s.run('preference','auto',False);s.run('preference','auto',True)
        s.tick(100);s.run()
        self.assertEqual(s.muts(),['wpa','leave'])
        self.assertTrue(s.p.manual())
        s.run('scan');s.run('join',B)
        self.assertFalse(s.p.manual())
        self.assertEqual(s.s['net'],B)
    def test_cancel_after_explicit_disconnect(self):
        s=self.s
        s.run('leave');s.run('scan')
        with patch.object(s.c,'connect',side_effect=controller.Cancelled):
            self.assertRaises(controller.Cancelled,s.run,'join',B)
        self.assertTrue(s.p.manual())
        self.assertFalse(s.c.saved_attempt)
        s.new();s.run()
        self.assertEqual(s.muts(),['leave'])
    def test_new_password_not_replayed_or_saved(self):
        s=self.s
        self.reject(E,'BadNewCredential',True)
        self.assertEqual(s.events[-1][2]['join_pause'],'failed')
        for i in range(10):
            s.tick(40);s.run()
        self.assertNotIn(E[1],s.p.all())
        self.assertEqual(s.ops('wpa'),[E])
        s.run('resume')
        self.assertEqual(s.ops('wpa'),[E,A])
        self.assertNotIn('BadNewCredential',repr((s.logs,s.events,s.c.__dict__)))
    def test_rekey_never_retries_unverified_secret(self):
        s=self.s
        old=s.p.get(A)
        self.reject(A,'BadNewCredential',True)
        self.assertEqual(s.events[-1][2]['join_pause'],'failed')
        s.tick(300);s.run()
        self.assertEqual(s.ops('wpa'),[A])
        self.assertEqual(s.p.get(A),old)
        observed=[]
        def record(name,**kw):
            if name=='wpa':
                observed.append(kw['pmk'])
            return s.call(name,**kw)
        s.c.call=record
        s.run('preference','auto',False);s.run('preference','auto',True);s.run()
        self.assertEqual(observed,[old])
        self.assertEqual(s.p.get(A),old)
    def test_rejected_rekey_on_live_network_never_switches(self):
        s=self.s
        s.s=state(A,True)
        old=s.p.get(A)
        s.run('scan')
        s.wpa_rc=124
        s.run('join',A,'BadNewCredential',True)
        self.assertEqual(s.events[-1][0],'join_failed')
        s.run('preference','auto',False);s.run('preference','auto',True)
        s.aps=[row(B,'excellent')]
        s.tick(100);s.run()
        self.assertEqual(s.muts(),['wpa'])
        self.assertEqual(s.s['net'],A)
        self.assertEqual(s.p.get(A),old)
    def test_late_dhcp_after_paused_manual_join(self):
        s=self.s
        s.run('leave')
        s.s=state(A)
        s.run('join',A)
        self.assertEqual(s.events[-1][0],'dhcp_timeout')
        s.tick();s.run()
        self.assertTrue(s.p.manual())
        s.s=state(A,True)
        s.tick();s.run();s.run()
        self.assertEqual([st['net'] for ev,st,_ in s.events if ev=='ready'],[A])
        self.assertFalse(s.p.manual())
    def test_expired_late_after_pause(self):
        s=self.s
        s.run('leave')
        s.s=state(A)
        s.run('join',A)
        self.assertEqual(s.events[-1][0],'dhcp_timeout')
        s.tick(61);s.s=state(A,True);s.run()
        self.assertTrue(s.p.manual())
        self.assertIsNone(s.c.late)
        self.assertFalse(any(ev=='ready' for ev,_,_ in s.events))
    def test_leave_invalidates_late(self):
        s=self.s
        s.run('leave')
        s.s=state(A)
        s.run('join',A)
        s.run('leave')
        s.s=state(A,True)
        s.tick();s.run()
        self.assertTrue(s.p.manual())
        self.assertFalse(any(ev=='ready' for ev,_,_ in s.events))
    def test_guard_and_radio_override(self):
        s=self.s
        self.reject()
        for opts in ({'abi':False},{'present':False},{'managed':True},{'config':'conflict'}):
            s.s=state(**opts);s.tick(45);s.run()
        self.assertEqual(s.muts(),['wpa'])
        s.s=state()
        s.run('power_off');s.new()
        s.run('preference','auto',False);s.run('preference','auto',True)
        s.tick(100);s.run()
        self.assertFalse(s.c.prefs['enabled'])
        self.assertEqual(s.muts(),['wpa'])

if __name__=='__main__':
    unittest.main(verbosity=2)
