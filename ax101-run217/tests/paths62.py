"""One real Dispatcher and policy store. Synthetic APs and system calls only."""
import sys,unittest,json,itertools
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from paths60 import scene,A,B,C,D,M,dispatch,away,lost,manager,row,reopen,ap,priv,storage
from tl57_paths import controller
import test_rc5
U=ap(36)
Q=ap(48,C[0])
K='dummy-entry-only-62'
inputs={'saved':C,'once':U,'restricted':C,'exact-edit':C,'alias':M,'edit':M,
        'open':D,'consent':D,'second':M,'temporary-edit':M,'first-save':U,'alias-disabled':M}
def prepare(b,kind):
    src=inputs[kind]
    b.delay=.2
    if kind in ('restricted','alias-disabled'):b.c.settings.profile(C,(False,0))
    if kind=='second':b.p.save(Q,'2'*64)
    b.aps[:]=[row(A),row(B),row(D)]+([dict(row(src),psk=True)] if src!=D else [])
    return src

def entry(b,kind,submit=dispatch):
    src=prepare(b,kind)
    submit(b,'scan')
    if src==D:submit(b,'join_open',src,kind=='consent')
    elif kind in ('once','first-save','exact-edit'):submit(b,'join',src,K,kind!='once')
    elif kind in ('edit','second','temporary-edit'):submit(b,'join_profile',src,C,K,kind!='temporary-edit')
    else:submit(b,'join',src)
    return src

def private(b,kind):
    if kind=='second':assert b.p.get(Q)=='2'*64
    assert (b.p.get(C)!='1'*64)==(kind in ('edit','second','exact-edit'))
    assert M[1] not in b.p.all() and (U[1] in b.p.all())==(kind=='first-save')
    disk=b' '.join(p.read_bytes() for p in b.p.new.rglob('*') if p.is_file())
    assert K.encode() not in disk and K not in repr((b.logs,b.events))
    if kind=='once':
        assert not any(x.encode() in disk for x in U[:2]+[controller.derive(U,K)])
        assert U[0] not in repr(b.c.pending_lease) and U[1] not in repr(b.c.pending_lease)

def live(b,n):
    s=b.sample()
    return s.get('net')==n and manager.ready(s) and s['ack_match'] and s['port_valid'] and s['route']

def matrix(kind,mode,dst=B):
    auto=mode.startswith('auto')
    retain=mode.endswith('retain')
    n=inputs[kind]
    with patch.object(test_rc5,'C',n),scene(worker=True,auto=not mode.startswith('manual')) as b:
        entry(b,kind)
        assert live(b,n),(kind,b.steps,b.events[-1][0])
        private(b,kind)
        c=b.c.pending_lease['client']
        assert bool(c.get('exit'))!=bool(c.get('origin')),(kind,b.steps)
        if kind in ('once','temporary-edit','second','alias-disabled','open','consent','restricted'):
            assert not c['origin'] and not b.c.move_ticket(b.sample())
        b.tick(181)
        dispatch(b,'scan')
        assert not b.c.binding
        if mode=='restart':reopen(b)
        start=len(b.steps)
        if mode not in ('live','restart'):
            b.lose(retain,dst,poll=False)
            b.s.update(ip=False,address='',ack_match=False,gateway='',gateways=[],route=False,onlink=False)
            for _ in range(8):
                b.tick(4)
                dispatch(b,'poll')
                if live(b,dst):break
        assert auto==bool(live(b,dst)),(kind,mode,b.steps[start:],b.events[-1][0])
        if not auto:
            assert not b.steps[start:]
            b.tick(4)
            dispatch(b,'scan')
            dispatch(b,'join',dst)
        steps=b.steps[start:]
        assert live(b,dst),(kind,mode,steps,b.events[-1][0])
        assert steps==([] if mode.endswith('free') else ['drop'])+['wpa','cache','start','ACK'],(kind,mode,steps)
        private(b,kind)
        assert not b.c.prefs['switch'] and not b.ops('renew') and not b.ops('radio_off')
        print('MATRIX62',kind,mode,int(not auto),','.join(steps),'PASS',flush=True)

class Entries(unittest.TestCase):
    def test_denials(self):
        for kind,fault in itertools.product(('once','edit','second'),('policy','boot','agent','stamp','busy','manual','change','management','stale','forgot')):
            with self.subTest(kind=kind,fault=fault),scene(worker=True) as b:
                n=entry(b,kind)
                assert live(b,n)
                i=len(b.steps)
                b.tick(4)
                dispatch(b,'scan')
                if fault=='policy':b.c.settings.profile(U if n==U else C,(False,0))
                if fault=='boot':b.c.boot='a'*12
                if fault=='agent':b.client='another'
                if fault=='stamp':b.c.pending_lease['client']['stamp']='f'*64
                if fault=='busy':b.s.update(client_busy=True)
                if fault=='manual':b.p.manual(True)
                if fault=='change':b.p.save(U if n==U else C,'7'*64)
                if fault=='management':b.s.update(managed=True)
                if fault=='stale':b.tick(50)
                if fault=='forgot':b.p.forget(n)
                dispatch(b,'join',B)
                self.assertEqual(b.steps[i:],[])
    def test_disk_failure(self):
        for kind in ('edit','exact-edit','first-save'):
            with self.subTest(kind=kind),scene(worker=True) as b:
                with patch.object(b.p,'save',side_effect=OSError('synthetic')) as save:
                    n=entry(b,kind)
                self.assertEqual(save.call_count,1)
                self.assertEqual(b.events[-1][0],'unsaved')
                self.assertTrue(live(b,n))
                self.assertEqual(b.p.get(C),'1'*64)
                self.assertNotIn(n[1],set(b.p.all())-{C[1]})
                self.assertFalse(b.c.pending_lease['client']['origin'])
                b.tick(4)
                dispatch(b,'scan')
                dispatch(b,'join',B)
                self.assertTrue(live(b,B))
    def test_replaced_during_association(self):
        for kind in ('edit','exact-edit','first-save'):
            with self.subTest(kind=kind),scene(worker=True) as b:
                previous=b.c.call
                other=U if kind=='first-save' else C
                def boundary(name,**kw):
                    r=previous(name,**kw)
                    if name=='wpa':b.p.save(other,'6'*64)
                    return r
                b.c.call=boundary
                entry(b,kind)
                self.assertTrue(b.p.get(other)=='6'*64)
                self.assertNotIn('start',b.steps)
                self.assertNotIn(M[1],b.p.all())
    def test_rejected_wpa(self):
        with scene(worker=True) as b:
            old=b.c.call
            def reject(name,**kw):
                if name=='wpa':return dict(rc=17,stage='guard')
                return old(name,**kw)
            b.c.call=reject
            entry(b,'edit')
            self.assertEqual(b.p.get(C),'1'*64)
            self.assertNotIn(M[1],b.p.all())
            self.assertTrue(live(b,A))
    def test_reselect_never_uses_one_time_key(self):
        with scene(worker=True) as b:
            entry(b,'once')
            dispatch(b,'join',B)
            self.assertTrue(live(b,B))
            b.lose(False,U,poll=False)
            b.aps[:]=[dict(row(U),psk=True),row(D)]
            i=len(b.steps)
            for _ in range(12):
                b.tick(6)
                dispatch(b,'poll')
            self.assertEqual(b.steps[i:],[])
            private(b,'once')
if __name__=='__main__':
    assert __debug__
    if '--matrix' in sys.argv:
        for case in itertools.product(inputs,('live','restart','auto-retain','manual-retain','auto-free','manual-free')):
            matrix(*case)
        print('MATRIX62=PASS',len(inputs)*6)
    else:unittest.main(verbosity=2)
