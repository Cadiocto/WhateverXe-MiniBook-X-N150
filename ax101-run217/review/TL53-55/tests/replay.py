"""AX101 independent functional tests. Real packaged Manager, Controller and priv.perform.
Synthetic radio, DHCP replies and monotonic clock. No live network or installations.
"""
import argparse, contextlib, json, pathlib, sys, tempfile, threading, unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('app',type=pathlib.Path)
p.add_argument('--case',default='')
args=p.parse_args()
app=args.app.resolve()
sys.path[:0]=[str(app),str(ROOT/'reference/tests')]
import manager, priv, controller, storage, reach, axio
from test_rc5 import Bench, A, B, C, D, port, row
from fixtures import ap
for mod in (manager,priv,controller,storage,reach,axio):
    if pathlib.Path(mod.__file__).resolve().parent!=app:
        raise RuntimeError('wrong import '+mod.__name__)
print('UNDER_TEST',axio.V,flush=True)
# Bench.call patches the RC5 XARP simulator even for "status". Supply the
# missing name ONLY on the historical RC4 comparator. No test invokes XARP.
if axio.V.startswith('1.4.9 ') and not hasattr(priv,'invalidate_incomplete'):
    priv.invalidate_incomplete=None
NEW=ap(26,'Later')
def label(net):
    return {tuple(A):'A',tuple(B):'B',tuple(C):'C',tuple(D):'D',():'-'}.get(tuple(net or ()), 'other')

class Model(Bench):
    def call(self,name,**kw):
        r=super().call(name,**kw)
        if name=='scan':
            r.update(source='umac' if self.s.get('net') else 'foreground',
                     full=False,age_ms=0)
        return r
    def run_os(self,cmd,seconds):
        r=super().run_os(cmd,seconds)
        if cmd==priv.IFC+['start','wait','0']:
            self.s.update(dhcp_sent=1,dhcp_recv=0)
        return r

@contextlib.contextmanager
def scene(auto=True,refresh=True,visible=True,worker=False):
    with contextlib.ExitStack() as stack:
        h=stack.enter_context(tempfile.TemporaryDirectory())
        if not worker:
            stack.enter_context(patch('reach.threading.Thread.start'))
        b=Model(h)
        m=b.c
        for k,v in dict(auto=auto,refresh=refresh,switch=False,external=not worker).items():
            m.settings.set(k,v)
        m.visible=visible
        m.last_good=A
        try:
            yield b
        finally:
            m.close()
            if m.thread.is_alive():
                m.thread.join(4)
                if m.thread.is_alive():
                    raise RuntimeError('live worker')

def advance(b,delta):
    end=b.t+delta
    while b.t<end:
        b.tick(min(1,end-b.t))
        b.run()

def trace(b,**extra):
    m=b.c
    print(json.dumps(dict(t=round(b.t,2),net=label(b.s['net']),lease=b.s['lease'],
           dhcp=b.s['rcs'].get('dhcp'),ip=bool(b.s.get('ip')),
           event=b.events[-1][0],auto=m.prefs['auto'],refresh=m.prefs['refresh'],switch=m.prefs['switch'],
           move_spent=bool(((m.pending_lease or {}).get('move') or {}).get('spent')),
           scans=[round(t,1) for t,k,v in b.actions if k=='scan'],
           wpa=[label(v) for v in b.ops('wpa')],steps=b.steps,**extra),sort_keys=True),flush=True)

class Recheck(unittest.TestCase):
    def timeout(self,b,delay=10000):
        self.assertTrue(manager.ready(b.s))
        self.assertFalse(b.c.prefs['switch'])
        b.delay=delay
        b.run('join',B)
        self.assertEqual(b.events[-1][0],'dhcp_timeout')
        self.assertEqual(b.s['net'],B)
        self.assertTrue(b.s['port_valid'])
        self.assertEqual(b.s['lease'],'SELECTING')
        self.assertEqual(b.s['rcs']['dhcp'],0)
        self.assertFalse(b.s['managed'] or b.s['ip'] or b.s['route'] or b.s['ack_id'])
        self.assertEqual(b.ops('wpa'),[B])
        self.assertEqual(b.steps.count('start'),1)
        self.assertFalse(manager.ready(b.events[-1][1]))

    def switch(self,destination,wait=0,auto=True,refresh=True,rescan=True):
        with scene(auto=auto,refresh=refresh) as b:
            self.timeout(b)
            advance(b,wait)
            if rescan:
                b.run('scan')
            self.assertTrue(b.c.fresh(destination))
            self.assertEqual(b.s['lease'],'SELECTING')
            self.assertFalse(b.s['managed'])
            # Only a future START can now succeed. Leave B's outstanding
            # scheduled reply at its original time.
            b.delay=0
            b.run('join',destination)
            trace(b,choice=label(destination))
            self.assertEqual(b.ops('wpa'),[B,destination])
            self.assertEqual(b.s['net'],destination)
            self.assertTrue(manager.ready(b.events[-1][1]))
            self.assertEqual(b.events[-1][0],'ready')
            self.assertFalse(b.ops('radio_off') or b.ops('radio_on') or b.ops('open'))
            self.assertEqual(b.steps.count('ACK'),1)

    def test_TL53_immediate_A(self):
        self.switch(A,rescan=False)
    def test_TL53_fresh_C(self):
        self.switch(C,9)
    def test_TL53_late_A(self):
        self.switch(A,185)
    def test_TL53_late_C(self):
        self.switch(C,185)
    def test_TL53_manual_only(self):
        self.switch(C,185,auto=False,refresh=False)
    def test_TL53_late_auto_off(self):
        self.switch(A,185,auto=False)

    def bound(self,mode):
        # The simulator owns the lease it just issued. Only the observations
        # of its default route / gateway can lag or be inconsistent.
        with scene() as b:
            old=b.now
            def snapshot(*a):
                s=old(*a)
                if s.get('net')==B and s['lease']=='BOUND':
                    if mode=='bad_gateway':
                        s.update(ack_match=False,gateway='192.0.2.2',gateways=['192.0.2.2'])
                    if mode=='no_gateway' or (mode=='late_gateway' and b.t<32):
                        s.update(ack_match=False,gateway='',gateways=[],route=False,onlink=False)
                return s
            b.now=snapshot
            b.run('join',B)
            self.assertEqual(b.events[-1][0],'dhcp_timeout')
            advance(b,10)
            before=b.events[-1][1]
            self.assertEqual(before['lease'],'BOUND')
            self.assertTrue(before['ip'] and before['ack_id'])
            self.assertEqual(manager.ready(before),mode=='late_gateway')
            b.run('scan')
            self.assertTrue(b.c.fresh(C))
            b.run('join',C)
            trace(b,choice='C',previous_mode=mode,previous_ip=before['ip'],
                  previous_route=before['route'],previous_ack_match=before['ack_match'])
            self.assertEqual(b.ops('wpa'),[B,C])
            self.assertEqual(b.s['net'],C)
            self.assertTrue(manager.ready(b.events[-1][1]))
            self.assertEqual(b.events[-1][0],'ready')
            self.assertFalse(b.ops('radio_off') or b.ops('radio_on') or b.ops('open'))

    def test_TL53_ip_without_gateway(self):
        self.bound('no_gateway')
    def test_TL53_gateway_mismatch(self):
        self.bound('bad_gateway')
    def test_control_late_gateway(self):
        self.bound('late_gateway')

    def test_TL53_worker_submit(self):
        with scene(worker=True) as b:
            b.delay=10000
            m=b.c
            first,second=threading.Event(),threading.Event()
            seen=[]
            def notify(g,k,s,e):
                b.events.append((k,s,e))
                seen.append(k)
                if k=='dhcp_timeout':
                    first.set()
                if k in ('conflict','ready','failed','join_failed','mismatch','unavailable','rescan'):
                    second.set()
            m.notify=notify
            self.assertTrue(m.submit('join',B))
            m.thread.start()
            self.assertTrue(first.wait(5),seen)
            # Once the first command is finished, reproduce the next
            # ordinary click through the public serial queue, with no races.
            import time
            until=time.monotonic()+3
            while time.monotonic()<until:
                with m.cv:
                    if m.active is None:break
                time.sleep(.005)
            self.assertTrue(m.fresh(C))
            b.delay=0
            self.assertTrue(m.submit('join',C))
            self.assertTrue(second.wait(5),seen)
            trace(b,choice='C',notifications=seen)
            self.assertEqual(b.ops('wpa'),[B,C])
            self.assertEqual(b.s['net'],C)
            self.assertIn('ready',seen)

    def scan(self,visible,auto=True):
        with scene(auto=auto,visible=visible) as b:
            self.timeout(b)
            advance(b,80)
            self.assertIsNone(b.c.late)
            prev=len(b.ops('scan'))
            self.assertGreater(prev,0)
            b.aps=list(b.aps)+[row(NEW)]
            advance(b,105 if visible else 303)
            after=len(b.ops('scan'))
            trace(b,visible=visible,auto_after_insert=after-prev,
                    later_known=any(r['net']==NEW for r in b.c.aps),due=b.c.scan_due)
            self.assertFalse(b.ops('open') or b.ops('radio_off') or b.ops('radio_on'))
            self.assertEqual(b.ops('wpa'),[B])
            self.assertGreater(after,prev)
            self.assertTrue(any(r['net']==NEW for r in b.c.aps))
            self.assertFalse(manager.ready(b.events[-1][1]))

    def test_TL54_visible(self):
        self.scan(True)
    def test_TL54_visible_auto_off(self):
        self.scan(True,False)
    def test_TL54_hidden(self):
        self.scan(False)

    def refresh_dhcp(self,delay,wait):
        with scene() as b:
            self.timeout(b)
            advance(b,wait)
            self.assertFalse(b.s['ip'] or b.s.get('ack_id'))
            self.assertEqual(b.s['lease'],'SELECTING')
            b.delay=delay
            start=b.t
            b.run('renew')
            trace(b,renew_s=round(b.t-start,2),ack_match=b.s.get('ack_match'),
                  confirmed=bool((b.c.pending_lease or {}).get('confirmed')))
            self.assertTrue(manager.ready(b.events[-1][1]))
            self.assertEqual(b.steps.count('ACK'),1)
            self.assertFalse(b.ops('open') or b.ops('radio_off'))
            self.assertIn(b.events[-1][0],('renewed','ready'))

    def test_TL55_first_bound(self):
        self.refresh_dhcp(0,0)
    def test_TL55_first_bound_delayed(self):
        self.refresh_dhcp(2,91)

    def test_control_healthy_switching(self):
        with scene() as b:
            for n in (C,A,B,A,C,A):
                b.run('join',n)
                self.assertEqual(b.s['net'],n)
                self.assertEqual(b.events[-1][0],'ready')
            self.assertEqual(b.steps.count('ACK'),6)
            self.assertNotIn('radio_off',b.steps)
            trace(b)

    def test_control_manual_scan_when_refresh_off(self):
        with scene(auto=False,refresh=False) as b:
            self.timeout(b)
            advance(b,185)
            self.assertEqual(b.ops('scan'),[])
            b.aps=list(b.aps)+[row(NEW)]
            b.run('scan')
            self.assertTrue(b.c.fresh(NEW))
            self.assertEqual(b.ops('wpa'),[B])
            self.assertEqual(b.steps.count('start'),1)
            trace(b)

    def test_control_late_ack(self):
        with scene() as b:
            self.timeout(b,100)
            advance(b,79)
            trace(b)
            self.assertTrue(manager.ready(b.events[-1][1]))
            self.assertEqual(b.steps.count('start'),1)
            self.assertEqual(b.ops('wpa'),[B])
            self.assertIn('ready',[k for k,s,x in b.events])

    def test_control_missing_ack(self):
        with scene(auto=False) as b:
            self.timeout(b)
            b.run('renew')
            trace(b)
            self.assertFalse(manager.ready(b.events[-1][1]))
            self.assertEqual(b.events[-1][0],'renew_failed')
            self.assertNotIn('ACK',b.steps)

    def test_control_ordinary_renew(self):
        with scene() as b:
            b.run('renew')
            trace(b)
            self.assertEqual(b.events[-1][0],'renewed')
            self.assertEqual(b.steps,['renew'])

    def test_control_managed(self):
        with scene() as b:
            self.timeout(b)
            b.s['managed']=True
            old=b.steps.copy()
            b.run('join',C)
            trace(b)
            self.assertEqual(b.steps,old)
            self.assertFalse(manager.ready(b.events[-1][1]))

    def test_control_off(self):
        with scene() as b:
            self.timeout(b)
            b.run('power_off')
            advance(b,40)
            trace(b)
            self.assertIn('radio_off',b.steps)
            self.assertEqual(b.ops('wpa'),[B])
            self.assertNotIn('radio_on',b.steps)
            self.assertEqual(b.steps.count('start'),1)

    def test_control_AP_loss(self):
        with scene() as b:
            self.timeout(b)
            b.s=port(None,3)
            b.delay=0
            b.ack_at=None
            b.aps=[row(D,'excellent',2),row(A,'good',2)]
            advance(b,35)
            trace(b)
            self.assertFalse(b.ops('open'))
            self.assertEqual(b.ops('wpa'),[B,A])
            self.assertTrue(manager.ready(b.events[-1][1]))

suite=unittest.TestSuite(Recheck(k) for k in unittest.defaultTestLoader.getTestCaseNames(Recheck)
                         if args.case in k)
if not suite.countTestCases():
    raise SystemExit('empty suite')
r=unittest.TextTestRunner(verbosity=2,stream=sys.stdout).run(suite)
print('RESULT',json.dumps(dict(tests=r.testsRun,failed=[t._testMethodName for t,_ in r.failures],
      errors=[t._testMethodName for t,_ in r.errors],skips=len(r.skipped)),sort_keys=True))
sys.exit(0 if r.wasSuccessful() else 1)
