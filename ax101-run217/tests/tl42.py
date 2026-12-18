"""Real Manager, Watch, storage and GTK callbacks. No RF, DNS or system changes."""
import threading
from unittest.mock import patch
import unittest
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'app'),str(ROOT/'review/TL39-42/tests')]
from fixtures import A,B,D,ap,row,storage
import test_rc4
from test_rc2 import live
import widgets,reach,manager,tray
args=sys.argv[:]
sys.argv.insert(1,str(ROOT))
import test_tl40 as review
sys.argv[:]=args

class Queue(unittest.TestCase):
    def setUp(self):
        self.s=test_rc4.Consent.sim(self,True)
        self.c=self.s.c
        self.go=threading.Event()
        self.gate=threading.Event()
        self.c.period=60
        self.addCleanup(self.stop)
    def stop(self):
        self.go.set()
        self.c.close()
        if self.c.thread.ident:
            self.c.thread.join(6)
        self.assertFalse(self.c.thread.is_alive())
        self.assertFalse(any(t.name=='ax101-settings' for t in threading.enumerate()))
    def paused(self,at='status'):
        call=self.c.call
        def backend(k,**kw):
            if k==at and not self.gate.is_set():
                self.gate.set()
                if not self.go.wait(6):
                    raise AssertionError('gate')
            return call(k,**kw)
        self.c.call=backend
        self.c.thread.start()
        self.assertTrue(self.gate.wait(5))
    def wait(self,test):
        with self.c.cv:
            self.assertTrue(self.c.cv.wait_for(test,6),'worker stalled')
    def idle(self):
        self.wait(lambda:self.c.active is None and self.c.pending is None)
    def commit(self):
        self.wait(lambda:not self.c.edits and not self.c.writing)
    def restart(self):
        self.stop()
        p=storage.Profiles(self.s.home)
        self.s.p=p
        return self.s.new()
    def test_priority_refresh_and_double_click(self):
        self.paused()
        for v in range(10):
            self.c.submit('profile',D,True,v)
            self.c.submit('refresh')
        self.c.submit('profile',D,False,9)
        self.c.submit('profile',D,False,9)
        self.commit()
        self.assertEqual(self.c.settings.profile(D),(False,9))
        # A stale UI render still sees the final choice until its ack arrives.
        self.assertEqual(self.c.policy_view(0)[0][tuple(D)][2][1:],(False,9))
        self.go.set()
        self.idle()
        self.assertEqual(self.restart().settings.profile(D),(False,9))
    def test_close_preserves_revoke(self):
        self.paused()
        self.c.submit('profile',D,False,5)
        self.c.close()
        self.assertEqual(self.restart().settings.profile(D),(False,5))
        self.assertFalse(self.s.ops('leave'))
    def test_close_preserves_forget(self):
        self.paused()
        self.c.submit('profile',D,True,9)
        self.c.submit('forget',D)
        self.c.submit('forget',D)
        self.c.close()
        self.restart()
        self.assertNotIn(D[1],self.s.p.displayed())
    def test_global_auto_off_before_power_cycle(self):
        self.paused()
        self.c.submit('preference','auto',False)
        self.c.submit('power_off')
        self.go.set()
        self.idle()
        self.c.submit('power_on')
        self.idle()
        self.assertEqual(self.s.ops('open'),[D])
        self.assertFalse(self.restart().prefs['auto'])
    def test_manual_leave_does_not_replace_revoke(self):
        self.paused()
        self.c.submit('leave')
        self.c.submit('profile',D,False,1)
        self.go.set()
        self.idle()
        self.assertTrue(self.s.p.manual())
        self.assertFalse(self.restart().settings.profile(D)[0])
    def test_off_does_not_wait_for_profile_io(self):
        off=threading.Event()
        call=self.c.call
        write=storage.write
        def disk(path,*a,**kw):
            if path.suffix=='.open':
                self.gate.set()
                if not self.go.wait(6):
                    raise AssertionError('disk')
            return write(path,*a,**kw)
        def backend(k,**kw):
            if k=='radio_off':
                off.set()
            return call(k,**kw)
        self.c.call=backend
        with patch.object(storage,'write',disk):
            self.c.thread.start()
            self.c.submit('profile',D,False,0)
            self.assertTrue(self.gate.wait(4))
            self.c.submit('power_off')
            self.assertTrue(off.wait(4))
            self.assertFalse(self.go.is_set())
            self.go.set()
            self.idle()
        self.assertFalse(self.restart().settings.profile(D)[0])
    def test_file_denied_and_explicit_recovery(self):
        self.paused()
        with patch.object(storage,'write',side_effect=PermissionError()):
            self.c.submit('profile',D,False,0)
            self.commit()
        self.assertTrue(self.c.policy_view(0)[2])
        c=self.restart()
        self.assertFalse(self.s.p.granted([row(D)]))
        self.assertTrue(c.policy_view(0)[2])
        self.s.run('profile',D,True,3)
        self.assertFalse(c.policy_view(0)[2])
        self.assertEqual(self.s.p.granted([row(D)]),{D[1]:D})
    def test_failed_forget_denies_after_restart(self):
        self.paused()
        with patch.object(self.s.p,'forget',side_effect=OSError()):
            self.c.submit('forget',D)
            self.commit()
        c=self.restart()
        self.assertFalse(c.settings.profile(D)[0])
        self.assertFalse(self.s.p.granted([row(D)]))
        self.s.run('forget',D)
        self.assertNotIn(D[1],self.s.p.displayed())
    def test_global_write_denied(self):
        self.paused()
        with patch.object(self.c.settings,'set',side_effect=OSError()):
            self.c.submit('preference','auto',False)
            self.commit()
        self.assertFalse(self.c.prefs['auto'])
        self.assertFalse(self.restart().prefs['auto'])
    def test_unclean_exit_quarantines_old_consent(self):
        storage.arm(self.c.session)
        c=self.s.new()
        self.assertFalse(c.prefs['auto'])
        self.assertFalse(self.s.p.granted([row(D)]))
        self.assertTrue(c.policy_view(0)[2])
        self.assertIn(A[1],self.s.p.all())
    def late(self,mode):
        self.s.s=live(None,epoch=3,ip=False,route=False)
        self.s.run('scan')
        self.assertTrue(self.c.fresh(D))
        self.c.submit('join_open',D,True)
        self.paused('open')
        if mode=='forget':
            self.c.submit('forget',D)
        else:
            self.c.submit('profile',D,False,6)
        self.commit()
        self.go.set()
        self.idle()
        self.assertEqual(self.s.ops('open'),[D,D])
        c=self.restart()
        self.assertFalse(self.s.p.granted([row(D)]))
        if mode=='forget':
            self.assertNotIn(D[1],self.s.p.displayed())
        else:
            self.assertEqual(c.settings.profile(D),(False,6))
    def test_late_consent_after_revoke(self): self.late('revoke')
    def test_late_consent_after_forget(self): self.late('forget')
    def test_thread_storm(self):
        self.paused()
        def toggle(v):
            for i in range(250):
                self.c.submit('profile',D,v,i%10)
                self.c.submit('preference','auto',v)
        tasks=[threading.Thread(target=toggle,args=(bool(i%2),)) for i in range(4)]
        for t in tasks:t.start()
        for t in tasks:t.join()
        self.c.submit('profile',D,False,7)
        self.c.submit('preference','auto',False)
        self.c.submit('power_off')
        self.go.set()
        self.idle()
        self.assertEqual(self.c.revision,2002)
        self.assertFalse(self.c.policy_view(0)[2])
        c=self.restart()
        self.assertEqual(c.settings.profile(D),(False,7))
        self.assertFalse(c.prefs['auto'])
        self.assertFalse(c.prefs['enabled'])
    def test_dialog_revoke_even_with_pending_off(self):
        self.paused()
        self.c.submit('power_off')
        self.c.submit('join_open',D,False)
        self.go.set()
        self.idle()
        self.assertFalse(self.restart().settings.profile(D)[0])
    def test_mixed_policy_watermark(self):
        # A coalesced later toggle must not acknowledge an intervening item.
        self.c.submit('profile',D,True,1)
        self.c.submit('profile',A,False,4)
        self.c.submit('profile',D,False,3)
        store=self.c._store
        def disk(kind,args):
            if args[0]==A:
                self.gate.set()
                if not self.go.wait(6):
                    raise AssertionError('disk')
            return store(kind,args)
        with patch.object(self.c,'_store',disk):
            self.c.thread.start()
            self.assertTrue(self.gate.wait(4))
            try:
                self.c.publish(self.c.seq,'status',self.s.s)
                shown=self.s.events[-1][2]['policy_rev']
                self.assertIn(tuple(A),self.c.policy_view(shown)[0])
            finally:
                self.go.set()
            self.idle()
    def test_global_io_not_before_radio_off(self):
        call=self.c.call
        off=threading.Event()
        write=manager.Settings._set
        def blocked(obj,k,v):
            if k=='auto':
                self.gate.set()
                if not self.go.wait(6):
                    raise AssertionError('disk')
            write(obj,k,v)
        def backend(k,**kw):
            if k=='radio_off':off.set()
            return call(k,**kw)
        self.c.call=backend
        with patch.object(manager.Settings,'_set',blocked):
            self.c.thread.start()
            self.c.submit('preference','auto',False)
            self.assertTrue(self.gate.wait(4))
            try:
                self.c.submit('power_off')
                self.assertTrue(off.wait(3))
            finally:
                self.go.set()
            self.idle()
        self.assertFalse(self.restart().prefs['enabled'])
    def test_denial_of_first_wpa_edit(self):
        self.paused()
        with patch.object(storage,'write',side_effect=PermissionError()):
            self.c.submit('profile',A,False,4)
            self.commit()
        c=self.restart()
        self.assertFalse(c.settings.profile(A)[0])
    def test_silent_store_loss(self):
        self.paused()
        with patch.object(storage,'write',return_value=None):
            self.c.submit('profile',D,False,2)
            self.commit()
        self.assertTrue(self.c.policy_view(0)[2])
        self.assertFalse(self.restart().settings.profile(D)[0])
    def test_silent_forget_loss(self):
        self.paused()
        with patch.object(self.s.p,'forget',return_value=None):
            self.c.submit('forget',D)
            self.commit()
        self.assertTrue(self.c.policy_view(0)[2])
        self.assertFalse(self.restart().settings.profile(D)[0])
    def test_silent_global_loss(self):
        self.paused()
        with patch('desktop.write',return_value=None):
            self.c.submit('preference','auto',False)
            self.commit()
        self.assertTrue(self.c.policy_view(0)[2])
        self.assertFalse(self.restart().prefs['auto'])
    def test_invalid_scan_excluded_before_ranking(self):
        c=self.c
        c.aps=[row(D),row(A)]
        c.scan_time=self.s.t
        c.cached=c.stale=c.partial=False
        self.assertIn(D[1],c.options()[0])
        for k in ('stale','partial','cached'):
            setattr(c,k,True)
            saved,opts=c.options()
            self.assertNotIn(D[1],saved)
            self.assertIn(A[1],saved)
            setattr(c,k,False)
        source=c.source
        for c.source in ('cached','unknown','busy'):
            self.assertNotIn(D[1],c.options()[0])
        c.source=source
        c.scan_time=self.s.t+1
        self.assertFalse(c.permit_open(D))
    def test_open_observation_quality(self):
        c=self.c
        c.aps=[row(D)]
        c.scan_time=self.s.t
        c.cached=c.stale=c.partial=False
        self.assertTrue(c.permit_open(D))
        for k in ('stale','partial','cached'):
            setattr(c,k,True)
            self.assertFalse(c.permit_open(D))
            setattr(c,k,False)
        for ap2 in (ap(50,D[0]),ap(4,'Other','none'),ap(4,D[0])):
            c.aps=[row(D),row(ap2)]
            self.assertFalse(c.permit_open(D))
        c.aps=[row(D)]
        self.s.tick(46)
        self.assertFalse(c.permit_open(D))

class Probe(unittest.TestCase):
    setUp=review.Review.setUp
    send=review.Review.send
    wait_probe=review.Review.wait_probe
    green=review.Review.green
    note=review.Review.note
    def clear(self):
        self.assertNotEqual(self.note(),tray.TEXT['internet'])
        self.assertEqual(self.note(),self.v.probe_note.set_tooltip_text.call_args.args[0])
        self.assertNotIn('Проверено',self.t.icon.set_tooltip_text.call_args.args[0])
        self.assertNotIn('Интернет доступен',widgets.describe(self.v.state,self.v.key,self.v.info))
        self.v.probe_note.get_style_context().remove_class.assert_any_call('positive')
    def test_identity(self):
        original=self.s.s
        for k in ('route_id','gateway','address','epoch','started_ns','lease_id',
                  'ack_id','resolver_id','dns_id','offered_dns_id','fw_faults'):
            with self.subTest(field=k):
                self.s.s=original
                self.green()
                self.s.s=dict(self.s.s,**{k:900})
                self.send()
                self.clear()
                self.wait_probe()
                self.send()
    def test_port_loss(self):
        self.green()
        self.s.s=dict(self.s.s,port_valid=False)
        self.send()
        self.clear()
    def test_external_disabled(self):
        self.green()
        self.s.run('preference','external',False)
        self.clear()
        self.assertIn('выключена',self.note())
    def test_failures_after_green(self):
        for status in ('portal','partial','other_route','tls_error','dns_down','gateway_down','unknown','unreachable'):
            with self.subTest(status=status):
                self.answer='internet'
                self.green()
                self.answer=status
                self.s.tick(reach.ONLINE_INTERVAL)
                self.send()
                self.clear()
                self.wait_probe()
                self.send()
                self.clear()
                self.assertEqual(self.note(),tray.TEXT[self.v.info['internet']])
    def test_manual_while_running(self):
        self.concurrent('internet')
    def test_manual_new_failure(self):
        self.concurrent('dns_down')
    def test_late_other_network(self):
        self.concurrent('partial',True)
    def concurrent(self,status,switch=False):
        gate,go=threading.Event(),threading.Event()
        s=self.s
        calls=[]
        def slow(snap):
            calls.append(snap)
            if len(calls)==1:
                gate.set()
                go.wait(5)
                return dict(probe='internet')
            return dict(probe=status)
        s.c.watch.probe=slow
        self.send()
        try:
            self.assertTrue(gate.wait(4))
            for _ in range(12):s.run('check')
            self.assertEqual(len(calls),1)
            self.assertTrue(calls[0]['_cancel'].is_set())
            self.clear()
            if switch:s.run('join',B)
        finally:
            go.set()
        self.wait_probe()
        self.send()
        self.wait_probe()
        self.send()
        self.assertEqual(len(calls),2)
        self.assertEqual(self.prev[-1],('status' if switch else 'checked',status))
        self.assertNotIn(('checked','internet'),self.prev[:-1])
    def test_delayed_callback_in_same_operation(self):
        self.green()
        info=self.v.info
        state=self.s.s
        self.s.s=dict(state,route_id='changed')
        self.send()
        self.t.apply(self.s.c.seq,'checked',state,dict(info,checks={'probe':'internet'}))
        self.clear()
    def test_late_green_after_external_off_intent(self):
        self.green()
        self.s.c.submit('preference','external',False)
        self.t.apply(self.s.c.seq,'status',self.s.s,self.v.info)
        self.clear()
    def test_stale_clock(self):
        self.green()
        self.s.tick(reach.MAX_AGE+1)
        self.send()
        self.clear()
    def test_tooltips(self):
        for name in (*reach.HOSTS,reach.WEB):
            self.assertIn(name,widgets.PROBE_HINT)
        for n in (reach.ONLINE_INTERVAL,reach.PORTAL_INTERVAL,reach.RETRY_INTERVAL):
            self.assertIn(str(n)+' с',widgets.PROBE_HINT)
        self.assertIn('по умолчанию выключено',widgets.SWITCH_HINT)
        self.assertIn('открытые',widgets.SWITCH_HINT)

if __name__=='__main__':
    unittest.main()
