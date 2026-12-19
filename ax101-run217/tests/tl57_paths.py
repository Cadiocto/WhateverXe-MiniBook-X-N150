"""New cases outside the 573. Real manager/helper, signed receipts, scripted device."""
import sys,unittest,time,threading,os,signal,json,tempfile,contextlib
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'review/TL56-57/tests'),str(ROOT/'tests')]
sys.argv.insert(1,sys.argv.pop(1) if len(sys.argv)>1 else str(ROOT/'app'))
from core import scene,dispatch,A,B,C,D,axio,manager,priv,storage,controller,reach,telemetry,row,port,label,Radio
from fixtures import ap

def go(b,n=C):
    b.delay=.25
    b.run('join',n)
    assert manager.ready(b.sample()) and b.s['net']==n
def lost(b,dst=B):
    b.lose(True,dst,poll=False)
    b.s.update(ip=False,address='',gateway='',gateways=[],route=False,ack_match=False)

class Paths(unittest.TestCase):
    def no_switch(self,b):
        self.assertFalse(b.ops('open') or b.ops('radio_off') or b.ops('radio_on') or b.c.prefs['switch'])

    def test_loss_then_agent_takeover(self):
        for case in ('agent','nwam','different_boot','no_proof','manual','revoked','new_key',
                     'different_generation','forgot','static','foreign_and_back','busy','wrong_ip'):
            with self.subTest(case=case),scene() as b:
                go(b)
                b.lose(True,poll=False)
                steps=b.steps.copy()
                if case=='agent':b.client='external'
                if case=='nwam':b.s.update(managed=True)
                if case=='different_boot':b.c.boot='a'*12
                if case=='no_proof':b.c.pending_lease=None
                if case=='manual':b.p.manual(True)
                if case=='revoked':b.c.settings.profile(C,(False,0))
                if case=='new_key':b.p.save(C,'3'*64)
                if case=='different_generation':b.s['started_ns']+=100
                if case=='forgot':b.p.forget(C)
                if case=='static':
                    prev=b.now
                    b.now=lambda *a:dict(prev(*a),config='static')
                if case=='foreign_and_back':
                    b.client='other'
                    b.sample()
                    b.client='local'
                if case=='busy':b.s['client_busy']=True
                if case=='wrong_ip':b.s.update(address='192.0.2.90')
                b.run()
                b.settle(35)
                self.assertEqual(steps,b.steps)
                self.no_switch(b)

    def test_detached_restart_and_mobile(self):
        for same_boot in (True,False):
            with scene() as b:
                go(b)
                lost(b)
                b.c.close()
                b.new()
                b.c.boot=('d' if same_boot else 'e')*12
                b.run()
                self.assertEqual(b.ops('wpa'),[C,B] if same_boot else [C])
                self.assertEqual(manager.ready(b.sample()),same_boot)
                self.no_switch(b)

    def test_compatible_mobile_then_home(self):
        with scene() as b:
            changed=ap(55,C[0])
            b.aps[:]=[dict(row(changed),psk=True)]
            b.run('scan')
            go(b,changed)
            lost(b,A)
            b.run()
            self.assertEqual(b.ops('wpa'),[changed,A])
            self.assertTrue(manager.ready(b.sample()))
            self.assertEqual(b.p.get(C),'1'*64)
            self.no_switch(b)

    def test_partial_disconnect_states(self):
        for phase in ('BOUND','RENEWING','REBINDING','INIT_REBOOT','PRE_BOUND','REQUESTING','SELECTING'):
            with self.subTest(phase=phase),scene() as b:
                if phase in ('PRE_BOUND','REQUESTING','SELECTING'):
                    b.delay=9999
                    b.run('join',C)
                    b.delay=.1
                else:go(b)
                lost(b)
                b.s['lease']=phase
                b.run()
                self.assertEqual(b.ops('wpa'),[C,B])
                self.assertEqual(b.steps.count('start'),2)
                self.assertEqual(b.steps.count('drop'),2)
                self.assertTrue(manager.ready(b.sample()))
                self.no_switch(b)

    def test_foreign_before_mutation(self):
        for stage in ('drain','wpa','fresh'):
            with scene() as b:
                go(b)
                lost(b)
                prev=b.c.call
                after=[]
                def race(name,**kw):
                    if name==stage:
                        b.client='other'
                        if name!='drain':b.s.update(lease='SELECTING',rcs={'dhcp':0},dhcp_sent=1)
                        after.append(b.steps.copy())
                    return prev(name,**kw)
                b.c.call=race
                b.run()
                self.assertTrue(after)
                self.assertEqual(after[0],b.steps)
                self.no_switch(b)

    def test_unanswered_drop_recheck(self):
        for did_drop in (False,True):
            with scene() as b:
                go(b)
                lost(b)
                prev=b.c.call
                def boundary(name,**kw):
                    if name!='drain':return prev(name,**kw)
                    if did_drop:prev(name,**kw)
                    return dict(rc=124,stage='drop')
                b.c.call=boundary
                b.run()
                b.settle(80)
                self.assertEqual(len(b.ops('drain')),2 if did_drop else 1)
                self.assertEqual(manager.ready(b.sample()),did_drop)
                self.assertEqual(b.ops('wpa'),[C,B] if did_drop else [C])
                self.no_switch(b)

    def test_deferred_clear_and_third_party(self):
        for takeover in (False,True):
            with scene() as b:
                go(b)
                lost(b)
                prev=b.c.call
                def delay(name,**kw):
                    r=prev(name,**kw)
                    if name=='drain':
                        b.s.update(tentative=True)
                        b.schedule=[(b.t+.4,dict(tentative=False))]
                    return r
                previous=b.now
                def view(*a):
                    if b.schedule and b.t>=b.schedule[0][0]:
                        b.s.update(b.schedule.pop()[1])
                        if takeover:b.client='other';b.s.update(lease='SELECTING',rcs={'dhcp':0})
                    return dict(previous(*a),tentative=b.s['tentative'])
                b.now=view
                b.c.call=delay
                b.run()
                self.assertEqual(b.ops('wpa'),[C] if takeover else [C,B])
                self.no_switch(b)

    def test_auto_route_only_once(self):
        for response in ('success','silent','changed','manual','no_router'):
            with self.subTest(case=response),scene() as b:
                go(b)
                b.break_route()
                if response=='manual':b.p.manual(True)
                old=b.now
                if response=='no_router':b.now=lambda *a:dict(old(*a),ack_router=False)
                prev=b.c.call
                def action(name,**kw):
                    if name=='renew' and response=='silent':
                        b.steps.append('renew')
                        return dict(rc=124,stage='ipadm')
                    if name=='renew' and response=='changed':b.client='other'
                    return prev(name,**kw)
                b.c.call=action
                b.settle(2)
                self.assertNotIn('renew',b.steps)
                b.settle(46)
                self.assertEqual(manager.ready(b.sample()),response=='success')
                self.assertEqual(b.steps.count('renew'),int(response in ('success','silent')))
                self.assertEqual(b.ops('wpa'),[C])
                self.assertEqual(b.steps.count('drop'),1)
                self.no_switch(b)
                if response=='silent':
                    b.c.close()
                    b.new()
                    b.c.boot='d'*12
                    b.settle(150)
                    self.assertEqual(b.steps.count('renew'),1)

    def test_route_recovers_before_action(self):
        with scene() as b:
            go(b)
            orig=b.s.copy()
            b.break_route()
            b.settle(2)
            b.s=orig
            b.settle(42)
            self.assertNotIn('renew',b.steps)
            self.assertTrue(manager.ready(b.sample()))

    def test_missing_own_client_after_bound(self):
        with scene() as b:
            go(b)
            from test_rc5 import empty
            b.s=empty(b.s)
            b.settle(34)
            self.assertTrue(manager.ready(b.sample()))
            self.assertEqual(b.steps.count('start'),2)
            self.assertEqual(b.steps.count('drop'),1)
            self.no_switch(b)

    def test_no_assumption_during_init_reboot(self):
        with scene() as b:
            go(b)
            b.s.update(lease='INIT_REBOOT',dhcp_recv=0,gateway='',gateways=[],route=False)
            b.settle(4)
            self.assertFalse(manager.ready(b.sample()))
            self.assertEqual(len(b.steps),5)
            b.reply()
            b.settle(10)
            self.assertTrue(manager.ready(b.sample()))
            self.assertEqual(b.ops('wpa'),[C])
            self.assertEqual(b.steps.count('start'),1)

    def test_skip_and_failure_distinct(self):
        with scene() as b:
            go(b)
            s=b.sample()
            outcomes=[telemetry.path_state(s,r) for r in (None,dict(probe='unknown',reason='exception'),
                                                    dict(probe='partial',attempted=3,failed=1,not_run=1))]
            self.assertEqual([o.get('measurement') for o in outcomes],['skipped','error','completed'])
            self.assertEqual(outcomes[2]['not_run'],1)
            self.assertEqual(outcomes[2]['failed'],1)

if __name__=='__main__':unittest.main(verbosity=2)
