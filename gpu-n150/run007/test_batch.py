from dataclasses import replace
from itertools import permutations
import unittest
from batch import prepare, Translation, Span, Refused
from safety import Device, Cookie, PAGE
from test_safety import user, screen, regions


def fixture():
    d = Device(1,screen,regions,'verified')
    actor = user(d,11)
    rows = []
    for i in range(4):
        segments = tuple(Cookie(1,1,Span('iova',(1<<34)+(i*4+n)*PAGE,PAGE),
                                Span('pa',(1<<35)+(i*4+n)*PAGE,PAGE)) for n in range(2))
        rows.append((i+1,Translation(1,1,segments,True,True),
                     Span('ppgtt',(1<<44)+i*2*PAGE,PAGE*2)))
    return d, actor, tuple(rows)


class Batch(unittest.TestCase):
    def empty(self,d):
        for name in ('objects','maps','vmas','fences','slots','rights','retired','exports'):
            self.assertFalse(getattr(d,name),name)
        self.assertEqual(d.reap(invalidated=True),0)

    def test_partial_rollback_keeps_neighbour(self):
        for index in range(3):
            for fault in ['allocation','publish','map']+[(p,i) for i in range(2)
                                                      for p in ('pin','map','sync')]:
                d,a,r = fixture()
                control, = prepare(d,a,r[3:])
                with self.assertRaises(Refused):
                    prepare(d,a,r[:3],fault=(index,fault))
                count = index + int(fault=='map')
                self.assertEqual(len(d.maps),1+count)
                self.assertEqual(set(d.rights),{control})
                with self.assertRaises(Refused):
                    d.reap(invalidated=False)
                self.assertEqual(len(d.objects),1+count)
                self.assertEqual(d.reap(invalidated=True),count)
                t = d.submit(a,control,r[3][2])
                d.complete(t)
                d.close(a,control)
                self.assertEqual(d.reap(invalidated=True),1)
                self.empty(d)

    def test_permuted_completions(self):
        for close_order in permutations(range(3)):
            for completion in permutations(range(3)):
                d,a,r = fixture()
                handles = prepare(d,a,r[:3])
                ts = [d.submit(a,h,r[i][2]) for i,h in enumerate(handles)]
                for i in close_order:
                    d.close(a,handles[i])
                    self.assertEqual(d.reap(invalidated=True),0)
                for n,i in enumerate(completion):
                    with self.assertRaises(Refused):
                        prepare(d,a,(r[i],))
                    d.complete(ts[i])
                    with self.assertRaises(Refused):
                        d.complete(ts[i])
                    self.assertEqual(d.reap(invalidated=True),1)
                    self.assertEqual(len(d.maps),2-n)
                self.empty(d)

    def test_malformed_second_reservation(self):
        d,a,r = fixture()
        slot,proof,va = r[1]
        for row in (None,(),(slot,r[0][1],va),(slot,proof,r[0][2]),
                    (slot,replace(proof,verified=False),va),(1,proof,va),
                    (slot,proof,replace(va,length=PAGE))):
            with self.assertRaises(Refused):
                prepare(d,a,(r[0],row))
            self.assertEqual(d.reap(invalidated=True),int(row==(slot,proof,r[0][2]))+1)
            self.empty(d)

    def test_quarantined_group(self):
        d,a,r = fixture()
        handles = prepare(d,a,r)
        tokens = [d.submit(a,h,r[i][2]) for i,h in enumerate(handles)]
        d.complete(tokens[1],error=True)
        for args in [(False,False),(False,True),(True,False)]:
            with self.assertRaises(Refused):
                d.recover(*args)
            self.assertEqual(len(d.maps),4)
        d.recover(True,True)
        self.assertEqual(d.reap(invalidated=True),4)
        with self.assertRaises(Refused):
            prepare(d,a,r)
        for t in tokens:
            with self.assertRaises(Refused):
                d.complete(t)
        self.empty(d)

    def test_bad_cardinality(self):
        d,a,r = fixture()
        for bad in [(),r*5,list(r),None]:
            with self.assertRaises(Refused):
                prepare(d,a,bad)
        self.empty(d)
