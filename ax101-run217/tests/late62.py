"""Old dhcpinfo snapshot observed after a successful new START."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from paths62 import A,B,C,M,U,scene,dispatch,live,entry,manager
class DelayedLease(unittest.TestCase):
    def test_prior_snapshot_after_start(self):
        for kind in ('same-subnet','edit','once'):
            for mode in ('live','loss'):
                with self.subTest(kind=kind,mode=mode),scene(worker=True) as b:
                    if kind=='same-subnet':
                        b.delay=.2
                        dispatch(b,'scan')
                        dispatch(b,'join',B)
                    else:entry(b,kind)
                    previous=b.sample()
                    i=len(b.steps)
                    now=b.now
                    seen=[]
                    def lag(*args):
                        current=now(*args)
                        if current.get('net')==A and current['lease']=='BOUND' and len(seen)<3:
                            seen.append(b.t)
                            # The agent and new port are current. Its reply data
                            # are still those of the previous transaction.
                            for key in ('ack_id','address','gateway','gateways','route','route_id',
                                        'lease_id','ip','ack_match','ack_address_match','onlink'):
                                current[key]=previous[key]
                        return current
                    b.now=lag
                    if mode=='live':
                        b.tick(4)
                        dispatch(b,'scan')
                        dispatch(b,'join',A)
                    else:
                        b.lose(True,A,poll=False)
                        b.s.update(ip=False,address='',ack_match=False,gateway='',gateways=[],route=False,onlink=False)
                        for _ in range(4):
                            b.tick(4)
                            dispatch(b,'poll')
                            if b.s.get('net')==A:break
                    self.assertEqual(len(seen),3)
                    self.assertTrue(live(b,A))
                    self.assertGreater(b.t,seen[-1])
                    self.assertEqual(b.steps[i:],['drop','wpa','cache','start','ACK'])
                    self.assertFalse(b.c.pending_lease['client']['lost'])
    def test_return_of_old_snapshot_after_restart(self):
        from paths60 import reopen
        with scene(worker=True) as b:
            b.delay=.2
            dispatch(b,'scan')
            dispatch(b,'join',B)
            previous=b.sample()
            dispatch(b,'join',A)
            self.assertTrue(live(b,A))
            reopen(b,False)
            now=b.now
            i=len(b.steps)
            def stale(*args):
                return dict(now(*args),ack_id=previous['ack_id'],lease_id=previous['lease_id'])
            b.now=stale
            dispatch(b,'poll')
            self.assertFalse(live(b,A))
            self.assertTrue(b.sample()['unconfirmed'])
            self.assertFalse(b.c.pending_lease['client']['lost'])
            b.now=now
            dispatch(b,'poll')
            self.assertTrue(live(b,A))
            self.assertEqual(b.steps[i:],[])
if __name__=='__main__':unittest.main(verbosity=2)
