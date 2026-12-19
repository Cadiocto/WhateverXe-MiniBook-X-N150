from dataclasses import replace
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run009'))
from test_video9 import scene,empty,NV,P,Refused


class Consumer(unittest.TestCase):
    def test_equal_but_invalid(self):
        class Alias(str): pass
        p,a,b,(r,)=scene()
        t=p.submit(*r)
        p.decoded(t)
        for key in ('width','height','stride','uv','modifier','format'):
            x=getattr(NV,key)
            bad=replace(NV,**{key:Alias(x) if type(x) is str else float(x)})
            self.assertEqual(NV,bad)
            with self.assertRaises(Refused):
                p.present(t,b,1,bad)
            self.assertEqual(p.frames[t].state,'ready')
            self.assertFalse(p.queue.pending or p.device.exports)
        p.present(t,b,1,NV)
        for event in ('render','idle'):p.signal(t,event)
        p.retire(t,invalidated=True)
        p.device.close(a,r[1])
        p.device.reap(invalidated=True)
        empty(self,p)
