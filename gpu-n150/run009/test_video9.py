from itertools import permutations,product
from dataclasses import replace
import unittest
from video9 import Pipeline,Surface,Refused
from test_present import setup

NV=Surface('NV12',64,32,128,4096)
P=replace(NV,format='P010')


def scene(n=1):
    q,a,b,rows,handles=setup(n)
    return Pipeline(q),a,b,[(a,h,rows[i][2],P if i%2 else NV) for i,h in enumerate(handles)]


def empty(test,pipe):
    test.assertFalse(pipe.frames or pipe.queue.pending or pipe.device.quarantined)
    for k in ('objects','maps','vmas','fences','slots','rights','retired','exports'):
        test.assertFalse(getattr(pipe.device,k),k)


class Video(unittest.TestCase):
    def test_surface(self):
        for fmt,stride in [('NV12',1920),('P010',3840)]:
            s=Surface(fmt,1920,1080,stride,stride*1080)
            s.checked(stride*1620)
            with self.assertRaises(Refused):
                s.checked(stride*1620-1)
        for key,bad in [('uv',4092),('uv',0xffffffff),('uv',4097),('width',63),('height',33),
                        ('width',True),('stride',126),('stride',0xfffffff0),
                        ('modifier','TILED'),('format','opaque')]:
            with self.assertRaises(Refused):
                replace(P,**{key:bad}).checked(8192)

    def test_triplets(self):
        for dec in permutations(range(3)):
            for show in permutations(range(3)):
                for order in product((False,True),repeat=3):
                    pipe,a,b,rows=scene(3)
                    d=pipe.device
                    t=[pipe.submit(*r) for r in rows]
                    for i in dec:
                        with self.assertRaises(Refused):
                            pipe.present(t[i],b,1,rows[i][3])
                        pipe.decoded(t[i])
                        pipe.present(t[i],b,1,rows[i][3])
                    d.exit_process(a[0])
                    d.exit_process(b[0])
                    for j,i in enumerate(show):
                        first,last=('idle','render') if order[i] else ('render','idle')
                        pipe.signal(t[i],first)
                        with self.assertRaises(Refused):
                            pipe.retire(t[i],invalidated=True)
                        self.assertEqual(len(d.fences),3-j)
                        pipe.signal(t[i],last)
                        pipe.retire(t[i],invalidated=True)
                        self.assertEqual(len(d.objects),2-j)
                    empty(self,pipe)

    def test_close_at_each_boundary(self):
        for who in (0,1):
            for point in range(5):
                p,a,b,(r,)=scene()
                d=p.device
                token=p.submit(*r)
                if point>=1:p.decoded(token)
                if point>=2:p.present(token,b,1,NV)
                if point>=3:p.signal(token,'idle')
                if point==4:p.signal(token,'render')
                d.exit_process((a,b)[who][0])
                if point==0:p.decoded(token)
                if point<2:
                    with self.assertRaises(Refused):
                        p.present(token,b,1,NV)
                else:
                    if point<3:p.signal(token,'idle')
                    if point<4:p.signal(token,'render')
                d.exit_process((b,a)[who][0])
                p.retire(token,invalidated=True,discard=point<2)
                empty(self,p)

    def test_slot_reuse(self):
        p,a,b,(r,)=scene()
        d=p.device
        old=None
        for i in range(250):
            t=p.submit(*r)
            if old:
                with self.assertRaises(Refused):p.decoded(old)
            p.decoded(t)
            with self.assertRaises(Refused):p.present(t,b,1,P)
            with self.assertRaises(Refused):p.submit(*r)
            p.present(t,b,1,NV)
            p.signal(t,'render')
            with self.assertRaises(Refused):p.signal(t,'render')
            p.signal(t,'idle')
            with self.assertRaises(Refused):p.retire(t,invalidated=False)
            with self.assertRaises(Refused):p.submit(*r)
            p.retire(t,invalidated=True)
            self.assertEqual((len(d.vmas),len(d.maps),len(d.rights)),(1,1,1))
            old=t
        d.close(a,r[1])
        d.reap(invalidated=True)
        empty(self,p)

    def test_partial(self):
        for domain,fault in [(2,None),(1,'map'),(1,'queue')]:
            p,a,b,rows=scene(3)
            with self.assertRaises(Refused):p.submit(*rows[0],fault='queue')
            t=[p.submit(*r) for r in rows]
            for k in t:p.decoded(k)
            p.present(t[0],b,1,NV)
            with self.assertRaises(Refused):p.present(t[1],b,domain,P,fault=fault)
            with self.assertRaises(Refused):p.retire(t[1],invalidated=True)
            p.retire(t[1],invalidated=True,discard=True)
            p.present(t[2],b,1,NV)
            self.assertEqual(len(p.device.fences),2)
            p.device.exit_process(a[0])
            p.device.exit_process(b[0])
            for k in (t[2],t[0]):
                for ev in ('idle','render'):p.signal(k,ev)
                p.retire(k,invalidated=True)
            empty(self,p)

    def test_quarantine(self):
        for fault in ('decoder','display','timeout','translation'):
            p,a,b,rows=scene(3)
            d=p.device
            t,u,v=[p.submit(*r) for r in rows]
            p.decoded(t)
            p.present(t,b,1,NV)
            p.decoded(u)
            if fault=='decoder':p.decoded(v,error=True)
            if fault=='display':p.signal(t,'error')
            if fault=='timeout':d.timeout()
            if fault=='translation':d.translation_changed()
            for k in range(15):
                with self.assertRaises(Refused):
                    p.recover(decoder_stopped=bool(k&1),renderer_stopped=bool(k&2),
                              scanout_stopped=bool(k&4),invalidated=bool(k&8))
                with self.assertRaises(Refused):p.present(u,b,1,P)
                self.assertEqual(len(d.maps),3)
            p.recover(decoder_stopped=True,renderer_stopped=True,scanout_stopped=True,invalidated=True)
            self.assertFalse(p.accepting)
            with self.assertRaises(Refused):p.signal(t,'idle')
            self.assertEqual(d.reap(invalidated=True),3)
            empty(self,p)

    def test_bad_owner_and_drain(self):
        p,a,b,(r,)=scene()
        for bad in (None,(),a[:2],b):
            with self.assertRaises(Refused):p.submit(bad,*r[1:])
        t=p.submit(*r)
        p.drain()
        with self.assertRaises(Refused):p.decoded([])
        p.decoded(t)
        with self.assertRaises(Refused):p.present(t,b,1,NV)
        p.retire(t,invalidated=True,discard=True)
        with self.assertRaises(Refused):p.submit(*r)
        p.device.close(a,r[1])
        p.device.reap(invalidated=True)
        empty(self,p)
