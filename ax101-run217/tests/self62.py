"""Last review. Race policy changes with selection, START and local repair."""
import sys,pathlib,unittest,threading,contextlib
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from paths62 import scene,entry,prepare,A,B,C,U,M,Q,K,live,dispatch,manager,priv,controller,storage
from route62 import obstruct,go

class Interlock(unittest.TestCase):
    def test_selection_snapshot(self):
        for kind in ('edit','once','exact-edit','first-save','second'):
            with self.subTest(kind=kind),scene(worker=True) as b:
                old=b.c.notify
                owner=U if kind in ('once','first-save') else C
                def notify(g,key,s,info):
                    old(g,key,s,info)
                    if key=='joining':b.p.save(owner,'5'*64)
                b.c.notify=notify
                entry(b,kind)
                self.assertEqual(b.steps,[])
                self.assertTrue(live(b,A))
                self.assertTrue(b.p.get(owner)=='5'*64)
    def test_queued_revoke(self):
        for kind in ('once','edit'):
            for stage in ('joining','associated','addressing'):
                with self.subTest(kind=kind,stage=stage),scene(worker=True) as b:
                    n=prepare(b,kind)
                    dispatch(b,'scan')
                    owner=U if kind=='once' else C
                    m=b.c
                    gate=threading.Event()
                    release=threading.Event()
                    def stop():
                        gate.set()
                        assert release.wait(5)
                    log=m.log
                    def trace(k,**val):
                        log(k,**val)
                        if k==stage=='associated':stop()
                    old=m.notify
                    def notify(g,key,s,info):
                        old(g,key,s,info)
                        if key==stage:stop()
                    m.log=trace
                    m.notify=notify
                    args=('join',n,K,False) if kind=='once' else ('join_profile',M,C,K,True)
                    assert m.submit(*args)
                    try:
                        assert gate.wait(3)
                        before=len(b.steps)
                        assert m.submit('forget',owner)
                    finally:release.set()
                    with m.cv:assert m.cv.wait_for(lambda:m.active is None and m.pending is None and not m.writing and not m.edits,6)
                    self.assertNotIn(owner[1],b.p.all())
                    self.assertEqual(b.steps[before:],[])
                    self.assertNotIn('start',b.steps)
                    self.assertNotIn(M[1],b.p.all())
    def test_cancelled_recovery(self):
        for fault in ('click','busy','other','renew-refused','revoke','late-ack','timeout'):
            with self.subTest(fault=fault),scene() as b:
                go(b)
                b.break_route()
                obstruct(b)
                old=b.c.call
                def at(name,**kw):
                    if name=='renew':
                        if fault=='renew-refused':return dict(rc=17,stage='guard')
                        if fault=='timeout':
                            old(name,**kw)
                            return dict(rc=124,stage='ipadm')
                    if name=='drain':
                        if fault=='busy':b.s.update(client_busy=True)
                        if fault=='late-ack':b.revision+=1
                        if fault=='other':
                            read=b.now
                            b.now=lambda *a:dict(read(*a),other_default=True)
                    return old(name,**kw)
                b.c.call=at
                i=len(b.steps)
                b.settle(6)
                if fault=='click':
                    b.tick(3)
                    b.run('scan')
                    b.run('join',B)
                if fault=='revoke':b.p.forget(C)
                b.settle(65)
                if fault=='click':
                    self.assertTrue(live(b,B))
                    self.assertEqual(b.steps[i:],['renew','ACK','drop','wpa','cache','start','ACK'])
                else:self.assertEqual(b.steps[i:],[] if fault=='renew-refused' else ['renew','ACK'])
    def test_detached_restart_unseen(self):
        from paths60 import reopen,away
        for kind in ('once','edit','second'):
            with self.subTest(kind=kind),scene(worker=True) as b:
                entry(b,kind)
                reopen(b,False)
                i=len(b.steps)
                away(b,B)
                self.assertEqual(b.steps[i:],[])
if __name__=='__main__':unittest.main(verbosity=2)
