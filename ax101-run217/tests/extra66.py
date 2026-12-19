"""Audit controls on the unchanged worker facade. No actual network traffic."""
import sys, pathlib, os, unittest, subprocess
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from boot66 import flow, A, B, C, dispatch, live, priv, poll, reopen, patch
class Durable(unittest.TestCase):
    def test_denial_after_first_receipt(self):
        for fault in ('revoke','key','forget','wrong_boot','client','manual'):
            with self.subTest(fault=fault),flow(ack=2,rejected=(.4,)) as b:
                done=[]
                pause=b.c.pause
                def cancel(d):
                    pause(d)
                    if done or b.zero is None or b.t-b.zero<.5:return
                    assert b.c.pending_lease.get('boot_bound')
                    done.append(True)
                    if fault=='revoke':b.c.settings.profile(A,(False,0))
                    if fault=='key':b.p.save(A,'3'*64)
                    if fault=='forget':b.p.forget(A)
                    if fault=='wrong_boot':b.c.boot='b'*12
                    if fault=='client':b.client='other'
                    if fault=='manual':b.p.manual(True)
                b.c.pause=cancel
                dispatch(b,'poll')
                self.assertTrue(done)
                poll(b,6)
                self.assertFalse(any(k=='ready' and s['net']==A for k,s,_ in b.events))
                self.assertFalse((b.c.pending_lease or {}).get('confirmed'))
                self.assertEqual(b.steps,['wpa','ACK'])

    def test_rejected_bound_after_start(self):
        for variant in ('early','middle','after'):
            def change(b,t,s):
                if t>=6:
                    if variant=='middle' and t<8:
                        s.update(dhcp_bad=2,dhcp_recv=2)
                    elif variant=='middle':
                        s.update(dhcp_bad=2,dhcp_recv=3)
                    elif variant=='early':
                        s.update(dhcp_bad=1,dhcp_recv=1)
                    elif variant=='after' and t>=12:
                        s.update(dhcp_bad=1,dhcp_recv=1,ack_id='returned-old',lease_id='other')
            with self.subTest(variant=variant),flow(ack=6,alter=change) as b:
                dispatch(b,'poll')
                poll(b,16)
                self.assertFalse(live(b,A))
                self.assertFalse(any(k=='ready' and s['dhcp_recv']<=s['dhcp_bad'] for k,s,_ in b.events))
                self.assertFalse(set(b.steps)&{'renew','drop','start','cache'})

    def test_still_claimed_after_restart(self):
        with flow(rejected=(.3,1.5),ack=28) as b:
            dispatch(b,'poll')
            self.assertTrue((b.c.pending_lease or {}).get('boot_bound'))
            self.assertFalse(live(b,A))
            reopen(b)
            poll(b,10)
            self.assertTrue(live(b,A))
            self.assertEqual(b.steps,['wpa','ACK'])
    def test_watch_pipe_and_no_next_query(self):
        from boot66 import controller,axio
        real=subprocess.Popen
        code="""import json,sys,select
assert json.loads(sys.stdin.readline())['watch']
closed=bool(select.select([0],[],[],1.0)[0])
print(json.dumps(dict(rc=16 if closed else 0)))
"""
        def launch(argv,**kw):
            self.assertEqual(argv,['/usr/bin/pfexec',axio.HELPER,'status'])
            return real([sys.executable,'-I','-c',code],**kw)
        with patch.object(subprocess,'Popen',side_effect=launch):
            self.assertEqual(controller.scan_helper(lambda:True,repair={},action='status')['rc'],16)
        for action,data in (('status',{}),('fresh',{'boot_ticket':'pending'})):
            def read(*a,**kw):
                axio.command(['unused'])
                self.fail('unexpected second query')
            with patch.object(priv,'perform',side_effect=read),patch.object(subprocess,'run') as command:
                self.assertEqual(priv.watched(action,data,lambda:True)['rc'],16)
                command.assert_not_called()
            self.assertIsNone(axio.observation_cancel.get())

if __name__=='__main__':
    assert __debug__ and sys.platform=='linux' and os.geteuid()
    unittest.main(argv=[sys.argv[0]],verbosity=2)
