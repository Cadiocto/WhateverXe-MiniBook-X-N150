"""Cross product not covered by the original manual-only samples."""
import sys,pathlib,unittest
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from paths60 import scene,enter,A,B,C,D,M,dispatch,away,lost,manager,row,reopen,ap

class Options(unittest.TestCase):
    def test_persistent_flag_on_rotated_explicit(self):
        for fault in ('ok','agent','policy','token'):
            with self.subTest(fault=fault),scene(worker=True,auto=False) as b:
                enter(b)
                b.tick(181)
                n=len(b.steps)
                lost(b,B)
                b.s.update(client_attached=True)
                if fault=='agent':b.client='other'
                if fault=='policy':b.c.settings.profile(C,(False,0))
                dispatch(b,'scan')
                prev=b.c.call
                def boundary(name,**kw):
                    if name=='wpa' and fault=='token':kw['radio_token']='1'*64
                    return prev(name,**kw)
                b.c.call=boundary
                dispatch(b,'join',B)
                self.assertEqual(b.steps[n:],['drop','wpa','cache','start','ACK'] if fault=='ok' else
                                 ['drop'] if fault=='token' else [])
                self.assertEqual(manager.ready(b.sample()),fault=='ok')

    def test_rotated_disabled_before_entry(self):
        for change in ('ok','reopen','revoke','key','ambiguous'):
            with self.subTest(change=change),scene(worker=True,auto=False) as b:
                b.c.settings.profile(C,(False,0))
                enter(b)
                n=len(b.steps)
                if change=='reopen':reopen(b)
                if change=='revoke':
                    b.c.settings.profile(C,(True,0))
                    b.c.settings.profile(C,(False,0))
                if change=='key':b.p.save(C,'2'*64)
                if change=='ambiguous':b.p.save(ap(51,C[0]),'2'*64)
                away(b,B)
                self.assertEqual(b.steps[n:],[])
                dispatch(b,'scan')
                dispatch(b,'join',B)
                ok=change in ('ok','reopen')
                self.assertEqual(b.steps[n:],['drop','wpa','cache','start','ACK'] if ok else [])
                self.assertEqual(manager.ready(b.sample()),ok)
                self.assertNotIn(M[1],b.p.all())

    def test_loss_when_global_auto_enabled(self):
        for src in (C,D):
            for mode in ('disabled','enabled','revoked'):
                with self.subTest(src=src[2],mode=mode),scene(worker=True) as b:
                    if src==C and mode=='disabled':b.c.settings.profile(C,(False,0))
                    if src==D and mode!='disabled':
                        b.delay=.2
                        dispatch(b,'scan')
                        dispatch(b,'join_open',src,True)
                    else:enter(b,src)
                    if mode=='revoked':b.c.settings.profile(src,(False,0))
                    n=len(b.steps)
                    away(b,B)
                    ok=mode!='revoked'
                    self.assertEqual(b.steps[n:],['drop','wpa','cache','start','ACK'] if ok else [])
                    self.assertEqual(manager.ready(b.sample()),ok)
                    self.assertEqual(b.ops('open'),[D] if src==D else [])
                    self.assertEqual(b.c.settings.profile(src)[0],mode=='enabled')

    def test_destination_replaced_in_flight(self):
        for phase in ('drain','wpa'):
            with self.subTest(phase=phase),scene(worker=True) as b:
                enter(b)
                b.tick(181)
                dispatch(b,'scan')
                n=len(b.steps)
                old=b.c.call
                def replace(action,**kw):
                    r=old(action,**kw)
                    if action==phase:b.p.save(B,'2'*64)
                    return r
                b.c.call=replace
                dispatch(b,'join',B)
                self.assertEqual(b.steps[n:],['drop'] if phase=='drain' else ['drop','wpa'])
                self.assertFalse(manager.ready(b.sample()))
if __name__=='__main__':unittest.main(verbosity=2)
