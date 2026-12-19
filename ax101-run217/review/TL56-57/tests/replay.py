"""Public contract tests. Real serial decision path on fake command output."""
from pathlib import Path
import json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import axio,manager,scene,dispatch,port,row,label,A,B,C,D
print('UNDER_TEST',axio.V,flush=True)
def trace(b,point):
    s=b.sample()
    guard=b.c.pending_lease or {}
    print('TRACE',json.dumps(dict(point=point,t=round(b.t,2),net=label(s['net']),epoch=s['epoch'],
        ip=s['ip'],gateway=s['gateway'],ack_match=s['ack_match'],lease=s['lease'],
        ready=manager.ready(s),event=b.events[-1][0],declared=guard.get('issued'),
        confirmed=guard.get('confirmed'),receipt=bool(guard.get('client')),move=bool(guard.get('move')),
        auto=b.c.prefs['auto'],switch=b.c.prefs['switch'],external=b.c.prefs['external'],
        scans=len(b.ops('scan')),wpa=[label(n) for n in b.ops('wpa')],steps=b.steps,
        errors=[[v.get('stage'),v.get('rc')] for k,v in b.logs if k=='dhcp_error'],
        reads=b.reads),sort_keys=True),flush=True)
class Review(unittest.TestCase):
    def policy(self,b):
        self.assertFalse(b.c.prefs['switch'])
        self.assertFalse(b.ops('open') or b.ops('radio_off') or b.ops('radio_on'))
    def joined(self,b,net):
        s=b.sample()
        self.assertEqual(net,s['net'])
        self.assertTrue(manager.ready(s),'new L3 proof missing, last event='+b.events[-1][0])
        self.assertTrue(s['ack_match'] and s['onlink'] and s['ip'])
        self.policy(b)
    def enter(self,b,net=C,late=False):
        b.delay=9999 if late else 0
        b.run('join',net)
        self.assertIn('start',b.steps)
        self.assertEqual(b.ops('wpa'),[net])
        if late:self.assertEqual(b.events[-1][0],'dhcp_timeout')
        else:self.joined(b,net)
        b.delay=0
        trace(b,'before')
    def transition(self,b,late=False,source=C,target=B,answer=3,retain=True):
        self.enter(b,source,late)
        b.reply_after=answer
        b.lose(retain,target)
        trace(b,'after-link-up')
        self.assertNotIn('open',b.steps)
        b.settle(185)
        trace(b,'after-185')
        self.policy(b)
    def route(self,b,wrong,wait):
        self.enter(b)
        s=b.sample()
        b.break_route(wrong)
        m=b.sample()
        self.assertTrue(m['ip'] and not m['ack_match'])
        self.assertEqual(s['ack_id'],m['ack_id'])
        self.assertEqual(s['epoch'],m['epoch'])
        b.settle(wait)
        self.assertEqual(b.ops('wpa'),[C])
        trace(b,'after-route-change')
    def test_TL56_bound_other_subnet(self):
        with scene(external=True) as b:
            self.transition(b)
            self.joined(b,B)
    def test_TL56_bound_same_address(self):
        with scene() as b:
            self.transition(b,source=B,target=A)
            self.joined(b,A)
    def test_TL56_selecting_then_new_ack(self):
        with scene() as b:
            self.transition(b,late=True)
            self.joined(b,B)
    def test_TL56_manual_third_after_ack(self):
        with scene() as b:
            self.transition(b)
            b.choose(A)
            trace(b,'manual-A')
            self.joined(b,A)
    def test_TL56_manual_third_no_reply(self):
        with scene() as b:
            self.transition(b,late=True,answer=None)
            b.choose(A)
            trace(b,'manual-A')
            self.joined(b,A)
    def test_TL56_manual_after_loss_auto_off(self):
        with scene(auto=False) as b:
            self.enter(b)
            b.reply_after=3
            b.lose(True,B)
            b.settle(6)
            self.assertEqual(b.ops('wpa'),[C])
            b.choose(B)
            b.settle(35)
            trace(b,'after-explicit-B')
            self.joined(b,B)
    def test_TL57_missing_after_confirmed(self):
        with scene(external=True) as b:
            self.route(b,False,4)
            b.choose(B)
            trace(b,'manual-B')
            self.joined(b,B)
    def test_TL57_mismatch_after_confirmed(self):
        with scene() as b:
            self.route(b,True,4)
            b.choose(A)
            trace(b,'manual-A')
            self.joined(b,A)
    def test_TL57_missing_after_confirmed_manual_only(self):
        with scene(auto=False) as b:
            self.route(b,False,185)
            b.choose(A)
            trace(b,'manual-A')
            self.joined(b,A)
    def test_TL57_explicit_renew_missing(self):
        with scene() as b:
            self.route(b,False,8)
            b.run('renew')
            trace(b,'explicit-renew')
            self.assertEqual(b.ops('wpa'),[C])
            self.joined(b,C)
    def test_TL57_explicit_renew_mismatch(self):
        with scene() as b:
            self.route(b,True,8)
            b.run('renew')
            trace(b,'explicit-renew')
            self.assertEqual(b.ops('wpa'),[C])
            self.joined(b,C)
    def test_TL56_worker_link_loss(self):
        with scene(worker=True) as b:
            dispatch(b,'join',C)
            self.joined(b,C)
            b.reply_after=3
            b.lose(True,B,poll=False)
            dispatch(b,'poll')
            for i in range(12):
                b.tick(8)
                dispatch(b,'poll')
            trace(b,'worker-recovered-link')
            self.joined(b,B)
    def test_TL57_worker_manual(self):
        with scene(worker=True) as b:
            dispatch(b,'join',C)
            self.joined(b,C)
            b.break_route()
            b.tick(5)
            dispatch(b,'scan')
            self.assertTrue(b.c.fresh(A))
            dispatch(b,'join',A)
            trace(b,'worker-manual-A')
            self.joined(b,A)
    def test_control_loss_client_gone(self):
        with scene() as b:
            self.transition(b,retain=False)
            self.joined(b,B)
    def test_control_timeout_client_gone(self):
        with scene() as b:
            self.transition(b,late=True,retain=False)
            self.joined(b,B)
    def test_control_route_restored_before_choice(self):
        with scene() as b:
            self.route(b,False,1)
            b.s=port(C,b.s['epoch'])
            self.joined(b,C)
            b.choose(B)
            self.joined(b,B)
    def test_control_renewing(self):
        with scene() as b:
            self.enter(b)
            b.s.update(lease='RENEWING')
            b.choose(B)
            self.joined(b,B)
    def test_control_manual_sequence(self):
        with scene(external=True) as b:
            for n in (C,A,B,C,B,A)*2:
                b.choose(n)
                self.joined(b,n)
            self.assertEqual(b.steps.count('start'),12)
            self.assertEqual(len(b.ops('wpa')),12)
    def test_control_timeout_next(self):
        with scene() as b:
            self.enter(b,late=True)
            b.choose(B)
            self.joined(b,B)
    def test_control_no_implicit_open(self):
        with scene() as b:
            self.enter(b)
            b.lose(False)
            self.joined(b,B)
            b.s=port(None,b.s['epoch'])
            b.aps[:]=[row(D,'excellent'),row([C[0],C[1],'none'],'excellent')]
            b.settle(90)
            self.policy(b)
            self.assertEqual(b.ops('wpa'),[C,B])
    def test_control_unknown_client_cold(self):
        with scene() as b:
            b.c.last_radio=None
            b.s=port(None,1)
            b.aps[:]=[row(B)]
            old=b.c.call
            def race(name,**kw):
                r=old(name,**kw)
                if name=='wpa':
                    b.s=port(B,2)
                    b.client='other'
                return r
            b.c.call=race
            b.run()
            b.settle(185)
            trace(b,'foreign-client')
            self.assertFalse(set(b.steps)&{'drop','start','renew','cache'})
            self.assertFalse(manager.ready(b.sample()))
    def test_control_foreign_agent_pending(self):
        with scene() as b:
            self.enter(b,late=True)
            old=list(b.steps)
            b.client='different-agent'
            b.choose(A)
            self.assertEqual(b.steps,old)
            self.assertFalse(manager.ready(b.sample()))
    def test_control_nwam(self):
        with scene() as b:
            self.enter(b)
            old=list(b.steps)
            b.break_route()
            b.s.update(managed=True)
            b.run('join',B)
            b.run('renew')
            self.assertEqual(b.steps,old)
    def test_control_no_automatic_wan_move(self):
        with scene(external=True) as b:
            self.enter(b)
            old=list(b.steps)
            # The common 3-field Watch message feeds the same outage to
            # RC4 and RC5. This checks policy only. No external traffic.
            w=b.c.watch
            for i in range(36):
                b.tick(4)
                w.out.put_nowait((w.ticket,dict(probe='unreachable'),b.t-.1))
                b.run()
            self.assertEqual(w.status,'unreachable')
            self.assertEqual(b.steps,old)
            self.joined(b,C)
if __name__=='__main__':
    if sys.argv[1:]==['--worker-only']:
        tests=unittest.TestSuite(Review(k) for k in ('test_TL56_worker_link_loss','test_TL57_worker_manual'))
    elif len(sys.argv)==1:
        tests=unittest.defaultTestLoader.loadTestsFromTestCase(Review)
    else:
        sys.exit('usage: replay.py APP [--worker-only]')
    result=unittest.TextTestRunner(verbosity=2,stream=sys.stdout).run(tests)
    print('COUNTS',json.dumps(dict(total=result.testsRun,
          fail=sorted(t.id().split('.')[-1] for t,_ in result.failures),
          error=sorted(t.id().split('.')[-1] for t,_ in result.errors),
          skipped=len(result.skipped))))
    sys.exit(0 if result.wasSuccessful() else 1)
