"""Model time at boundaries. Dispatches on the real worker. See boot66.py."""
import sys, pathlib, os, itertools, unittest
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from boot66 import (flow,A,B,C,D,dispatch,live,storage,priv,controller,manager,
                    enabled,settle,check,axio,row,reopen,label,patch,poll,no_side_effects)

class Timing(unittest.TestCase):
    def test_deadlines(self):
        for flag,threshold in itertools.product(('carrier','busy','dad'),(1.25,1.5,3,4,16)):
            for offset in (-.001,0,.001):
                t=round(threshold+offset,3)
                with self.subTest(flag=flag,t=t),flow(rejected=(.25,.75),ack=1,**{flag:t}) as b:
                    dispatch(b,'poll')
                    duration=round(b.t-b.zero,4)
                    self.assertLessEqual(duration,16)
                    self.assertGreaterEqual(duration,min(t,16))
                    self.assertEqual(live(b,A),t<=16)
                    before=b.ops('fresh')[:]
                    poll(b,6)
                    self.assertEqual(live(b,A),t<=16)
                    self.assertEqual(b.ops('fresh'),before)
                    no_side_effects(b,True)
                    print('BOUNDARY66',flag,t,duration,len(before),'ready' if live(b,A) else 'expired',flush=True)

    def test_slow_and_changed(self):
        for fault in ('elapsed','boot','profile','generation','agent','primary','reset','rollback','counter_flicker','disabled'):
            def change(b,t,s):
                if t>=.5:
                    if fault=='generation':s['started_ns']+=1
                    if fault=='primary':s['primary']=True
                    if fault=='agent':s['agent_id']='other'
                    if fault=='reset':s['dhcp_recv']=0
                    if fault=='rollback':s['dhcp_bad']=0
                    if fault=='disabled':s['survey']=dict(s['survey'],disabled=True)
                    if fault=='counter_flicker' and t==.5:s['dhcp_sent']=1
            with self.subTest(fault=fault),flow(rejected=(0,),busy=1,ack=1,alter=change) as b:
                call=b.c.call
                def boundary(n,**kw):
                    r=call(n,**kw)
                    if n=='fresh' and not r['rc']:
                        if fault=='elapsed':b.tick(17)
                        if fault=='boot':b.c.boot='f'*12
                        if fault=='profile':b.p.save(A,'3'*64)
                    return r
                b.c.call=boundary
                dispatch(b,'poll')
                poll(b,8)
                self.assertFalse(live(b,A))
                self.assertFalse((b.c.pending_lease or {}).get('confirmed'))
                self.assertEqual(b.steps,['wpa','ACK'])

    def test_loss_before_binding(self):
        for dst,condition,retain in itertools.product((A,B),('carrier','busy','dad'),(False,True)):
            with self.subTest(dst=label(dst),condition=condition,retain=retain),flow(C,ack=None,**{condition:3}) as b:
                pause=b.c.pause
                def cancel(d):
                    pause(d)
                    if b.s.get('net')==C and b.t-b.zero>=.5:
                        assert not (b.c.pending_lease or {}).get('boot_bound')
                        b.lose(retain,dst,poll=False)
                b.c.pause=cancel
                dispatch(b,'poll')
                for i in range(16):
                    b.tick(2)
                    dispatch(b,'poll')
                    if live(b,dst):break
                self.assertTrue(live(b,dst),(b.steps,b.events[-1][0]))
                self.assertEqual(b.steps,['wpa']+['drop']*int(retain)+['wpa','cache','start','ACK'])
                self.assertFalse(b.c.prefs['switch'])
                enabled(b);settle(b)
                self.assertEqual(check(b,dst,b.sample(),'ok')['result'],'internet')
                print('LOSS66',label(dst),condition,int(retain),b.steps,flush=True)

    def test_interruption(self):
        for intent in ('power_off','join','revoke','exit'):
            with self.subTest(intent=intent),flow(C,ack=None,busy=4) as b:
                b.aps.append(row(A,'weak'))
                pause=b.c.pause
                triggered=[]
                def cancel(d):
                    pause(d)
                    if b.zero is None or triggered:return
                    triggered.append(True)
                    if intent=='exit':b.c.close()
                    elif intent=='revoke':self.assertTrue(b.c.submit('profile',C,False,0))
                    elif intent=='power_off':self.assertTrue(b.c.submit('power_off'))
                    else:self.assertTrue(b.c.submit('join',A))
                b.c.pause=cancel
                dispatch(b,'poll')
                self.assertTrue(triggered)
                self.assertFalse(any(k=='ready' and s['net']==C for k,s,_ in b.events))
                self.assertFalse(b.ops('open') or b.ops('renew') or 'start' in b.steps)
                if intent=='power_off':self.assertFalse(b.c.prefs['enabled'])
                self.assertLess(b.t-b.zero,16)
                self.assertFalse(any(k=='failure' and e.get('exc') for k,e in b.logs))

    def test_ap_loss_takeover(self):
        for fault in ('agent','profile','boot','run','unknown','replaced','other_route','ambiguous'):
            with self.subTest(fault=fault),flow(C,ack=None,busy=3) as b:
                pause=b.c.pause
                original=b.now
                def cancel(d):
                    pause(d)
                    if b.s.get('net')==C and b.t-b.zero>=.5:
                        b.lose(True,B,poll=False)
                        if fault=='agent':b.client='other'
                        if fault=='boot':b.c.boot='e'*12
                        if fault=='profile':b.p.forget(C)
                        if fault=='replaced':b.p.save(C,'3'*64)
                        if fault=='run':b.s.update(epoch=3)
                        if fault=='unknown':b.now=lambda *a:dict(original(*a),client_unsafe=True)
                        if fault=='other_route':b.now=lambda *a:dict(original(*a),other_default=True)
                        if fault=='ambiguous':b.now=lambda *a:dict(original(*a),config='conflict')
                b.c.pause=cancel
                dispatch(b,'poll')
                poll(b,30)
                self.assertEqual(b.steps,['wpa'])
                self.assertFalse(b.ops('open'))

    def test_fresh_age(self):
        for age in (29.999,30,30.001):
            with self.subTest(age=age),flow(ack=.5) as b:
                original=b.c.call
                def slow(n,**kw):
                    r=original(n,**kw)
                    if n=='wpa':b.tick(age-.25)
                    return r
                b.c.call=slow
                dispatch(b,'poll')
                self.assertEqual(live(b,A),age<=30)
                self.assertEqual(b.steps,['wpa','ACK'])

if __name__=='__main__':
    assert __debug__ and sys.platform=='linux' and os.geteuid()
    unittest.main(argv=[sys.argv[0]],verbosity=2)
