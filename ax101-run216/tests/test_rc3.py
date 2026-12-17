"""Tray production paths with fake clock, helper replies and desktop sink."""
import html,importlib.util,json,sys,unittest
from unittest.mock import Mock,patch
from pathlib import Path
import test_app as old
import storage,controller,axio,telemetry
from test_app import A,B,CANARY,IP,RT,RAW

def state(net=None,good=False,**kw):
    kw.setdefault('abi',True)
    return old.state(net,good,**kw)

class RC3(unittest.TestCase):
    setUp=old.Test.setUp
    tick=old.Test.tick

    def polls(self,n=1):
        for i in range(n):
            self.tick(4)
            self.c.work(self.c.seq,'poll',())

    def mut(self):
        return [a for _,a in self.actions if a!='status']

    def timeout(self,auto=False):
        self.status=lambda:state(A,lease='PRE_BOUND')
        self.c.connect(0,state(),A,auto=auto)
        self.assertEqual(self.messages[-1],'backoff' if auto else 'dhcp_timeout')

    def test_delayed_port_then_bound_no_mutation(self):
        self.rc=124
        self.status=lambda:state(A if self.t>8 else None,self.t>22)
        self.c.connect(0,state(),A)
        self.assertEqual(self.mut(),['wpa'])
        self.assertEqual(self.messages[-1],'ready')
        self.assertGreater(self.t,22)
        self.assertLess(self.t,41)

    def test_auto_third_error_resets_cooldown(self):
        self.c.retry=2
        self.rc=126
        self.status=lambda:state(A,True)
        self.c.connect(0,state(),A,auto=True)
        self.polls(30)
        self.assertEqual((self.c.retry,self.c.next_auto,self.c.blocked),(0,0,False))
        self.assertEqual(self.mut(),['wpa'])
        self.assertEqual(self.messages.count('ready'),1)

    def test_unconfirmed_observations(self):
        for fields in (dict(abi=False),dict(abi=None),dict(managed=True),dict(ip=False),
                       dict(config='static'),dict(lease='PRE_BOUND'),dict(tentative=True),
                       dict(route=False),dict(present=False),dict(unconfirmed=True)):
            with self.subTest(fields=fields):
                self.rc=125
                self.status=lambda:state(A,True,**fields)
                self.c.connect(0,state(),A)
                self.assertNotIn('ready',self.messages)
                self.assertEqual(set(self.mut()),{'wpa'})

    def test_failed_status_cannot_certify_link(self):
        self.c.call=lambda a,**d:dict(rc=124,state=state(A,True))
        self.c.connect(0,state(),A)
        self.assertEqual(self.messages[-1],'join_failed')

    def test_abi_port_incoherent(self):
        self.rc=124
        self.status=lambda:axio.decode(RAW,IP,'iwx0 BOUND',RT,'disabled','1-0-36-5180')
        self.c.connect(0,state(),A)
        self.assertNotIn('ready',self.messages)

    def test_wrong_bssid_ssid_or_security(self):
        self.rc=124
        for net in [B,['Other',A[1],'wpa'],[A[0],A[1],'none']]:
            self.status=lambda:state(net,True)
            self.c.connect(0,state(),A)
            self.assertEqual(self.messages[-1],'mismatch')
        self.assertNotIn('ready',self.messages)

    def test_real_failure_bounded(self):
        self.rc=126
        self.c.connect(0,state(),A)
        self.assertEqual(self.messages[-1],'join_failed')
        self.assertTrue(16<=self.t<17)
        self.assertEqual(self.mut(),['wpa'])
        self.assertLess(len(self.actions),30)

    def test_transient_single_sample(self):
        self.rc=124
        self.status=lambda:state(A,True) if self.t==0 else state()
        self.c.connect(0,state(),A)
        self.assertEqual(self.messages[-1],'join_failed')

    def test_rekey_cannot_confirm_itself(self):
        self.rc=126
        self.status=lambda:state(A,True)
        self.c.connect(0,state(A,True),A,CANARY,True)
        self.polls(10)
        self.assertNotIn('ready',self.messages)
        self.assertEqual(self.p.get(A),'a'*64)
        self.assertEqual(self.mut(),['wpa'])

    def test_unknown_key_never_written(self):
        self.rc=124
        self.status=lambda:state(A,True)
        self.c.notify=Mock()
        self.c.connect(0,state(),A,CANARY,True)
        _,key,_,extra=self.c.notify.call_args[0]
        self.assertEqual(key,'ready')
        self.assertTrue(extra['key_unsaved'])
        self.assertEqual(self.p.get(A),'a'*64)

    def test_same_old_lease_not_success_on_error_or_poll(self):
        self.rc=124
        self.status=lambda:state(A,True,lease_id='stale')
        self.c.connect(0,state(B,True,lease_id='stale'),A)
        self.assertEqual(self.messages[-1],'dhcp_timeout')
        self.polls(20)
        self.assertNotIn('ready',self.messages)
        self.assertTrue(self.c.guard_path.exists())
        self.status=lambda:state(A,True,lease_id='fresh')
        self.polls(10)
        self.assertFalse(self.c.guard_path.exists())
        self.assertEqual(self.messages.count('ready'),1)
        self.assertEqual(self.mut(),['wpa'])

    def test_prebound_proof_required_when_epoch_missing(self):
        self.rc=124
        self.status=lambda:state(A,True,lease_id='')
        self.c.connect(0,state(B,True,lease_id=''),A)
        self.polls()
        self.assertNotIn('ready',self.messages)
        self.status=lambda:state(A,lease='PRE_BOUND')
        self.polls()
        self.status=lambda:state(A,True,lease_id='')
        self.polls(5)
        self.assertEqual(self.messages.count('ready'),1)

    def test_late_auto_recovery_no_second_dhcp(self):
        self.timeout(auto=True)
        self.polls(7)
        self.status=lambda:state(A,True)
        self.polls(40)
        self.assertEqual(self.messages.count('ready'),1)
        self.assertEqual(self.mut(),['wpa','renew'])
        self.assertEqual(self.c.retry,0)

    def test_failed_dhcp_still_can_retry(self):
        self.timeout(auto=True)
        self.tick(61)
        self.polls()
        self.assertEqual(self.mut(),['wpa','renew','renew'])

    def test_late_user_password_not_retained(self):
        self.status=lambda:state(A,lease='PRE_BOUND')
        self.c.connect(0,state(),A,CANARY,True)
        self.assertNotIn(CANARY,repr(self.c.late))
        self.assertNotIn(storage.derive(A,CANARY),repr(self.c.late))
        self.status=lambda:state(A,True)
        self.c.notify=Mock()
        self.polls()
        _,key,_,extra=self.c.notify.call_args[0]
        self.assertTrue(extra['key_unsaved'])
        self.assertEqual(key,'ready')
        self.assertEqual(self.p.get(A),'a'*64)

    def test_late_wrong_ap_and_return(self):
        self.timeout()
        self.status=lambda:state(B,True)
        self.polls()
        self.status=lambda:state(A,True)
        self.polls()
        self.assertNotIn('ready',self.messages)

    def test_confirmed_disconnect_clears_intent(self):
        self.timeout()
        self.status=lambda:state()
        self.polls()
        self.status=lambda:state(A,True)
        self.polls()
        self.assertNotIn('ready',self.messages)

    def test_failed_observation_is_not_a_change_of_intent(self):
        self.timeout()
        for fields in [dict(abi=False),dict(route=False,config='unknown',rcs={'routes':124}),
                       dict(managed=True,rcs={'nwam':124})]:
            self.status=lambda:state(A,True,**fields)
            self.polls()
            self.assertNotIn('ready',self.messages)
        self.status=lambda:state(A,True)
        self.polls(4)
        self.assertEqual(self.messages.count('ready'),1)

    def test_other_manager_takes_over(self):
        self.timeout()
        self.status=lambda:state(A,True,managed=True)
        self.polls()
        self.status=lambda:state(A,True)
        self.polls()
        self.assertNotIn('ready',self.messages)

    def test_new_rekey_supersedes_timeout(self):
        self.timeout()
        self.rc=124
        self.status=lambda:state(A,True)
        self.c.work(0,'join',(A,CANARY,True))
        self.polls()
        self.assertEqual(self.p.get(A),'a'*64)
        self.assertIn('join_failed',self.messages)
        self.assertNotIn('ready',self.messages)

    def test_leave_cancels(self):
        self.timeout()
        self.status=lambda:state(A,True)
        self.c.work(0,'leave',())
        self.polls(3)
        self.assertNotIn('ready',self.messages)
        self.assertTrue(self.p.manual())

    def test_no_replay_after_restart(self):
        self.timeout()
        self.c=controller.Controller(storage.Profiles(self.home),self.c.notify,self.c.log,
                                     self.c.call,lambda:self.t,self.tick)
        self.status=lambda:state(A,True)
        self.polls(5)
        self.assertNotIn('ready',self.messages)
        self.assertEqual(self.mut(),['wpa','renew'])

    def test_cancel_during_passive_wait(self):
        self.rc=124
        self.status=lambda:state(A,True)
        self.c.pause=lambda n:self.c.submit('leave')
        with self.assertRaises(controller.Cancelled):
            self.c.connect(0,state(),A)
        self.assertEqual(self.messages,['joining'])

    def test_close_at_late_poll(self):
        self.timeout()
        def closing():
            self.c.close()
            return state(A,True)
        self.status=closing
        with self.assertRaises(controller.Cancelled):
            self.polls()
        self.assertNotIn('ready',self.messages)

    def test_real_journal_and_tray_notification(self):
        net=['Lab<&>%s',A[1],'wpa']
        notify=Mock()
        gi=Mock()
        gi.repository.Notify=notify
        gi.repository.GLib.markup_escape_text=lambda x:html.escape(x,quote=False)
        with patch.dict(sys.modules,{'gi':gi,'gi.repository':gi.repository}):
            spec=importlib.util.spec_from_file_location('testtray',Path(controller.__file__).with_name('tray.py'))
            tray=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(tray)
            ui=tray.Tray.__new__(tray.Tray)
            ui.icon=Mock()
            ui.ctrl=self.c
            ui.message=''
            ui.log=self.c.log=telemetry.Journal(self.home/'journal',boot=('f'*12,1))
            self.c.notify=ui.apply
            self.rc=126
            self.status=lambda:state(net,True)
            self.c.connect(0,state(),net,CANARY,True)
            make=notify.Notification.new
            make.assert_called_once()
            self.assertIn('Lab&lt;&amp;&gt;%s',make.call_args[0][1])
            self.assertIn('не сохранён',make.call_args[0][1])
            self.assertNotIn('интернет',make.call_args[0][1].lower())
            self.rc=0
            self.status=lambda:state(A,lease='PRE_BOUND')
            self.c.connect(0,state(),A)
            self.assertIn('не подтверждён',ui.message)
            self.status=lambda:state(A,True)
            self.polls(5)
            self.assertEqual(make.call_count,3)
            self.assertIn(A[0],make.call_args[0][1])
            self.assertNotIn('не подтверждён',ui.message)
            self.c.submit('leave')
            ui.apply(0,'ready',state(A,True),{})
            self.assertEqual(make.call_count,3)
            data=(self.home/'journal'/'events').read_text()
            for word in (CANARY,A[0],net[0],A[1],storage.derive(net,CANARY),'a'*64):
                self.assertNotIn(word,data)
            rows=list(map(json.loads,data.splitlines()))
            self.assertTrue(any(r.get('action')=='wpa' and r.get('rc')==126 for r in rows))
            self.assertEqual(sum(r.get('event')=='notify' and r.get('phase')=='ready' for r in rows),2)

if __name__=='__main__':
    unittest.main(verbosity=2)
