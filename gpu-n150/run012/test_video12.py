import unittest
from video12 import Screen,Refused
from test_stream import stream,sample,shutdown,empty


class Playback(unittest.TestCase):
    def test_flip_and_repeat(self):
        for fmt in ('NV12','P010'):
            s,a,b,rows=stream()
            d=Screen(s)
            f,*args=sample(fmt,1)
            s.format(f)
            t=s.submit(1,rows[0])
            d.decoded(t,30000,*args)
            with self.assertRaises(Refused):d.vblank(40000,t)
            d.render(t)
            with self.assertRaises(Refused):d.vblank(29999,t)
            d.vblank(40000,t)
            d.vblank(60000)
            self.assertEqual(d.ready,{1:30000})
            with self.assertRaises(Refused):d.idle(t)
            with self.assertRaises(Refused):d.vblank(60000)
            same,*payload=sample(fmt,3)
            u=s.submit(3,rows[1])
            d.decoded(u,71000,*payload)
            d.render(u)
            d.vblank(80000,u)
            self.assertEqual(d.events,[(40000,1),(60000,1),(80000,3)])
            with self.assertRaises(Refused):d.release(t,True)
            d.idle(t)
            with self.assertRaises(Refused):d.release(t,False)
            with self.assertRaises(Refused):s.submit(4,rows[0])
            d.release(t,True)
            with self.assertRaises(Refused):d.vblank(100000,t)
            v=s.submit(4,rows[0])
            p,data,ref=payload
            with self.assertRaises(Refused):d.decoded(v,90000,p,bytes(len(data)),ref)
            with self.assertRaises(Refused):d.stop(False)
            d.stop(True)
            d.idle(u)
            d.release(u,True)
            self.assertEqual([s.count[k] for k in ('missing','rejected','repeat','shown','decoded','released')],[1,1,1,2,3,2])
            self.assertEqual(d.ready,{})
            shutdown(s,a,b)
            empty(self,s.pipe)

    def test_cancel_switch(self):
        for fmt in ('NV12','P010'):
            s,a,b,rows=stream()
            d=Screen(s)
            f,*args=sample(fmt,1)
            s.format(f)
            t,u,v=[s.submit(i+1,r) for i,r in enumerate(rows)]
            d.decoded(t,100,*args)
            d.decoded(u,90,*args)
            d.render(u)
            s.format(sample('NV12' if fmt=='P010' else 'P010',4)[0])
            with self.assertRaises(Refused):d.vblank(130,u)
            with self.assertRaises(Refused):d.stop(True)
            self.assertFalse(d.decoded(v,120,*args))
            d.cancel(t)
            with self.assertRaises(Refused):d.idle(t)
            with self.assertRaises(Refused):d.cancel(t)
            d.stop(True)
            with self.assertRaises(Refused):d.vblank(140)
            d.complete_cancel(t)
            for x in t,u:
                d.idle(x)
                d.release(x,True)
            self.assertEqual([s.count[k] for k in ('superseded','cancelled','released','shown')],[1,2,2,0])
            self.assertEqual(d.ready,{})
            shutdown(s,a,b)
            empty(self,s.pipe)
