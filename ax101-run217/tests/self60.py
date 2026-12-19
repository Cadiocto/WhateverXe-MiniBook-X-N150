"""Follow-up review. Use the actual command queue and native snapshot parser."""
import sys,pathlib,unittest
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from paths60 import scene,enter,A,B,C,D,M,dispatch,away,manager

class Continuity(unittest.TestCase):
    def test_healthy_source_changed(self):
        for fault in ('profile','same_key','policy','disabled','agent','boot','busy'):
            with self.subTest(fault=fault),scene(worker=True) as b:
                enter(b,C)
                n=len(b.steps)
                if fault=='profile':b.p.save(C,'3'*64)
                if fault=='same_key':b.p.save(C,'1'*64)
                if fault=='policy':
                    b.c.settings.profile(C,(False,0))
                    b.c.settings.profile(C,(True,0))
                if fault=='disabled':b.c.settings.profile(C,(False,0))
                if fault=='boot':b.c.boot='a'*12
                if fault=='agent':b.client='other'
                if fault=='busy':b.s.update(client_busy=True)
                b.tick(4)
                dispatch(b,'scan')
                dispatch(b,'join',B)
                self.assertEqual(b.steps[n:],[])

    def test_no_default_route_explicit(self):
        for src in (C,D,M):
            for fault in ('route','agent','changed','multiple'):
                with self.subTest(src=src[1][-2:],fault=fault),scene(worker=True,auto=False) as b:
                    if src==C:b.c.settings.profile(C,(False,0))
                    enter(b,src)
                    b.tick(180)
                    b.break_route()
                    n=len(b.steps)
                    if fault=='agent':b.client='other'
                    if fault=='changed':b.p.forget(D) if src==D else b.p.save(C,'3'*64)
                    if fault=='multiple':
                        old=b.now
                        def multiple(*args):
                            return dict(old(*args),gateways=['192.0.2.1','192.0.2.99'])
                        b.now=multiple
                    dispatch(b,'scan')
                    dispatch(b,'join',B)
                    self.assertEqual(b.steps[n:],['drop','wpa','cache','start','ACK'] if fault=='route' else [])
                    if fault=='route':
                        self.assertTrue(manager.ready(b.sample()))
                        self.assertEqual(b.s['net'],B)
                    self.assertFalse(b.c.prefs['switch'] or b.c.prefs['auto'])

    def cycle(self,automatic,fault):
        with scene(worker=True) as b:
            enter(b,C)
            b.tick(4)
            dispatch(b,'scan')
            m=b.c
            if automatic:
                m.settings.set('switch',True)
                m.settings.set('external',True)
                m.watch.tick=lambda *a,**k:None
                m.watch.prolonged=lambda:True
            old=m.call
            n=len(b.steps)
            hit=[]
            def race(name,**kw):
                if name==fault:
                    hit.append(name)
                    b.client='other'
                    b.s.update(lease='SELECTING',rcs={'dhcp':0},dhcp_sent=1)
                if name=='wpa' and fault=='token':
                    hit.append(name)
                    kw['transfer_token']='0'*64
                if name=='wpa' and fault=='redirect':
                    hit.append(name)
                    kw['net']=M
                return old(name,**kw)
            m.call=race
            if automatic:
                self.assertTrue(m.alternative(m.seq,b.sample()))
            else:dispatch(b,'join',C,'12345678',True)
            if fault=='clean':
                self.assertEqual(b.steps[n:],['drop','wpa','cache','start','ACK'])
                self.assertTrue(manager.ready(b.sample()))
                self.assertTrue(b.c.pending_lease.get('client',{}).get('origin'))
                self.assertEqual(b.s['net']!=C,automatic)
                if automatic:m.settings.set('external',False)
                away(b,C if automatic else B)
                self.assertTrue(manager.ready(b.sample()))
                self.assertEqual(b.steps[n+5:],['drop','wpa','cache','start','ACK'])
            else:
                self.assertTrue(hit)
                self.assertEqual(b.steps[n:],{'fresh':['drop','wpa'],'drain':[]}.get(fault,['drop']))
            self.assertFalse(b.ops('renew') or b.ops('open') or b.ops('radio_off'))

    def test_change_key(self):
        for fault in ('clean','drain','wpa','fresh','token','redirect'):
            with self.subTest(fault=fault):self.cycle(False,fault)

    def test_opt_in_failover(self):
        for fault in ('clean','drain','wpa','fresh','token','redirect'):
            with self.subTest(fault=fault):self.cycle(True,fault)

if __name__=='__main__':unittest.main(verbosity=2)
