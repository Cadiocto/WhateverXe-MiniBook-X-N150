"""All operations use in-memory tuples. No hardware addresses are accessed."""
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Barrier

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'run004'))
from safety import Device, Refused, PAGE, Cookie, Translation, Span
from test_safety import user, certify, screen, regions, mapping, va


def pages(n):
    return tuple(Cookie(1,1,Span('iova',(1<<34)+i*2*PAGE,PAGE),
                        Span('pa',(1<<35)+i*3*PAGE,PAGE)) for i in range(n))


def race(*actions):
    start = Barrier(len(actions), timeout=15)
    def run(action):
        start.wait()
        try:
            return True, action()
        except Refused as exc:
            return False, str(exc)
    with ThreadPoolExecutor(len(actions)) as pool:
        return list(pool.map(run, actions))


class Resources(unittest.TestCase):
    def setUp(self):
        self.d = d = Device(1,screen,regions,'verified')
        self.p = user(d,11)
        self.q = user(d,22)
        self.seg = pages(3)

    def create(self, m, segments=None, **kw):
        items = self.seg if segments is None else segments
        return self.d.create(self.p,1,m,items,kw.pop('size',len(items)*PAGE),
                             zeroed=True,**kw)

    def denied(self, fn, *args, **kw):
        with self.assertRaises(Refused):
            fn(*args, **kw)

    def test_map_reservation_is_exclusive_until_retired(self):
        d = self.d
        m = certify(d,*self.seg)
        # A conflicting certificate could otherwise outlive the original BO.
        for i in range(3):
            c = self.seg[i]
            self.denied(certify,d,replace(c,pa=mapping.pa))
            self.denied(certify,d,replace(c,iova=mapping.iova))
        bo = self.create(m)
        self.denied(d.cancel_map,m)
        d.close(self.p,bo)
        self.denied(certify,d,*self.seg)
        self.assertEqual(d.reap(invalidated=True),1)
        self.denied(self.create,m)
        other = certify(d,*self.seg)
        d.cancel_map(other)
        self.denied(self.create,other)
        self.assertFalse(d.maps)

    def test_cookie_order_coverage_and_rollback(self):
        d = self.d
        m = certify(d,*self.seg)
        for bad in ((),self.seg[:2],self.seg[::-1],self.seg+(mapping,),
                    (self.seg[0],mapping,self.seg[2])):
            self.denied(self.create,m,bad)
        for size in (2*PAGE,4*PAGE,True,1<<39):
            self.denied(self.create,m,size=size)
        phases = [(p,i) for i in range(3) for p in ('pin','map','sync')]
        for index,fault in enumerate(['allocation',*phases,'publish']):
            self.denied(self.create,m,fault=fault)
            self.assertEqual(d.audit[-1],('rollback',tuple(reversed(phases[:max(0,index-1)]))))
            self.assertFalse(d.objects or d.slots or d.rights or d.vmas or d.fences)
        for source in ('prime','userptr',None):
            self.denied(self.create,m,source=source)
        self.create(m)

    def test_map_bounds_and_unknown_translation(self):
        d = self.d
        proof = Translation(1,1,self.seg,True,True)
        for kw in [dict(domain=7),dict(generation=2),dict(verified=1),dict(in_sync=None),
                   dict(ggtt_inactive=1),dict(segments=()),dict(segments=pages(257))]:
            self.denied(d.certify,replace(proof,**kw))
        for i in range(3):
            c = self.seg[i]
            for bad in [replace(c,bounce=True),replace(c,generation=2),replace(c,domain=4),
                        replace(c,pa=Span('pa',(1<<39)-PAGE,PAGE)),
                        replace(c,iova=Span('iova',1<<39,PAGE)),
                        replace(c,pa=screen.backing[-1]),replace(c,iova=self.seg[(i+1)%3].iova)]:
                self.denied(certify,d,*self.seg[:i],bad,*self.seg[i+1:])
        self.assertFalse(d.maps)
        seg = pages(256)
        self.create(certify(d,*seg),seg)

    def test_active_ggtt_and_injected_errors(self):
        d,p = self.d,self.p
        a = self.create(certify(d,*self.seg))
        v = replace(va,length=3*PAGE)
        self.denied(d.bind,p,a,Span('ggtt',1<<27,v.length),synced=True)
        self.denied(d.bind,p,a,v,synced=True,fault='map')
        self.assertFalse(d.vmas)
        d.bind(p,a,v,synced=True)
        self.denied(d.submit,p,a,v,fault='queue')
        self.assertFalse(d.fences)
        token = d.submit(p,a,v)
        d.translation_changed()
        self.denied(d.complete,token)
        self.denied(d.reap,invalidated=True)
        self.denied(d.recover,True,False)
        self.assertIn(a,d.objects)
        d.recover(True,True)
        self.assertEqual(d.reap(invalidated=True),1)
        self.denied(d.submit,p,a,v)
        self.denied(certify,d,*self.seg)
        self.assertEqual(d.generation,2)

    def shared(self):
        d,p,q = self.d,self.p,self.q
        bo = self.create(certify(d,*self.seg))
        h = d.grant(p,bo,q)
        v = replace(va,length=3*PAGE)
        d.bind(q,h,v,synced=True)
        return bo,h,v

    def test_both_serial_orders(self):
        for first in (False,True):
            d,p,q = self.d,self.p,self.q
            bo,h,v = self.shared()
            if first:
                t = d.submit(q,h,v)
            d.revoke(p,bo,h)
            self.denied(d.submit,q,h,v)
            d.close(p,bo)
            if first:
                self.assertEqual(d.reap(invalidated=True),0)
                d.complete(t)
            self.assertEqual(d.reap(invalidated=True),1)
            self.assertFalse(any((d.vmas,d.rights,d.fences,d.maps,d.retired)))

    def test_submit_races_with_retirement(self):
        d,p,q = self.d,self.p,self.q
        for i in range(60):
            bo,h,v = self.shared()
            retire = (lambda:d.revoke(p,bo,h),lambda:d.close(p,bo),lambda:d.close(q,h))[i%3]
            (won,t),(done,_) = race(lambda:d.submit(q,h,v),retire)
            self.assertTrue(done)
            self.denied(d.submit,q,h,v)
            if i%3 != 1:
                d.close(p,bo)
            if won:
                self.assertEqual(d.reap(invalidated=True),0)
                self.assertIs(d.fences[t],bo)
                d.complete(t)
            self.assertEqual(d.reap(invalidated=True),1)
            self.assertFalse(any((d.objects,d.fences,d.vmas,d.rights,d.maps,d.retired)))

    def test_single_import_concurrent_close_and_reuse(self):
        d,p,q = self.d,self.p,self.q
        bo = self.create(certify(d,*self.seg))
        offer = d.export(p,bo,q)
        results = race(*[lambda:d.import_bo(q,offer,1)]*4)
        self.assertEqual(sum(ok for ok,_ in results),1)
        v = replace(va,length=3*PAGE)
        (bound,_),(closed,_) = race(lambda:d.bind(q,offer,v,synced=True),
                                     lambda:d.close_file(*q[:2]))
        self.assertTrue(closed)
        self.assertEqual(len(d.retired),int(bound))
        newfile = d.open_file(q[0],1)
        new = q[0],newfile,d.context(q[0],newfile,1)
        self.denied(d.bind,new,offer,v,synced=True)
        self.denied(d.submit,new,offer,v)
        d.close(p,bo)
        self.assertEqual(d.reap(invalidated=True),1)
        self.assertFalse(any((d.exports,d.rights,d.retired,d.vmas)))

    def test_parallel_submit_and_complete(self):
        d,q = self.d,self.q
        bo,h,v = self.shared()
        tokens = [t for ok,t in race(*[lambda:d.submit(q,h,v)]*4) if ok]
        self.assertEqual(len(tokens),1)
        done = race(*[lambda:d.complete(tokens[0])]*4)
        self.assertEqual(sum(ok for ok,_ in done),1)
        self.assertIsNone(d.objects[bo]['fence'])


if __name__ == '__main__':
    unittest.main()
