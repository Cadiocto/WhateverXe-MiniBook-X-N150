"""Authenticated references are opaque. These are unit tests, never kernel calls."""
import unittest
from dataclasses import replace
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run004'))
from safety import Device, Refused, PAGE, Span
from test_safety import user, allocate, screen, regions, mapping, va


class Access(unittest.TestCase):
    def setUp(self):
        self.d=d=Device(1,screen,regions,'verified')
        self.o=o=user(d,10)
        self.q=user(d,20)
        self.s=(*o[:2],d.context(*o[:2],2))
        self.a=a=allocate(d,o,1,mapping)
        d.bind(o,a,va,synced=True)

    def denied(self, fn, *args, **kw):
        with self.assertRaises(Refused):
            fn(*args,**kw)

    def test_tl_gpu_001(self):
        d,o,a=self.d,self.o,self.a
        for other in (self.s,self.q,None,(None,None,None),(self.q[0],*o[1:]),
                      (o[0],self.q[1],o[2]),(*o[:2],None)):
            self.denied(d.bind,other,a,va,synced=True)
            self.denied(d.submit,other,a,va)
            self.denied(d.grant,other,a,self.q)
        self.assertEqual(len(d.vmas),1)
        self.assertFalse(d.fences)
        d.complete(d.submit(o,a,va))
        print('TL-GPU-001: foreign bind and submit refused; owner completed')

    def test_share_and_revoke(self):
        d,o,q,a=self.d,self.o,self.q,self.a
        for other in (self.s,q):
            h=d.grant(o,a,other)
            self.denied(d.grant,other,h,o)
            self.denied(d.export,other,h,o)
            d.bind(other,h,va,synced=True)
            self.denied(d.submit,other,a,va)
            t=d.submit(other,h,va)
            d.revoke(o,a,h)
            self.denied(d.submit,other,h,va)
            self.denied(d.bind,other,h,va,synced=True)
            self.assertEqual(d.reap(invalidated=True),0)
            d.complete(t)
            self.denied(d.submit,other,h,va)
            d.reap(invalidated=True)
        d.complete(d.submit(o,a,va))

    def test_import_only_once_and_only_designated_target(self):
        d,o,q,a=self.d,self.o,self.q,self.a
        offer=d.export(o,a,q)
        self.denied(d.import_bo,self.s,offer,1)
        self.denied(d.bind,q,offer,va,synced=True)
        d.import_bo(q,offer,1)
        self.denied(d.import_bo,q,offer,1)
        d.bind(q,offer,va,synced=True)
        d.complete(d.submit(q,offer,va))
        d.revoke(o,a,offer)
        self.denied(d.submit,q,offer,va)
        b=d.export(o,a,q)
        d.revoke(o,a,b)
        self.denied(d.import_bo,q,b,1)

    def test_context_reuse(self):
        d,o,s,a=self.d,self.o,self.s,self.a
        h=d.grant(o,a,s)
        d.bind(s,h,va,synced=True)
        d.close_context(s)
        new=(*o[:2],d.context(*o[:2],2))
        for actor in (s,new):
            self.denied(d.submit,actor,h,va)
            self.denied(d.bind,actor,h,va,synced=True)
        self.denied(d.submit,o,replace(a),va)

    def test_file_and_process_reuse(self):
        d,o,q,a=self.d,self.o,self.q,self.a
        h=d.grant(o,a,q)
        d.bind(q,h,va,synced=True)
        d.close_file(*q[:2])
        f=d.open_file(q[0],1)
        new=q[0],f,d.context(q[0],f,1)
        self.denied(d.submit,new,h,va)
        d.exit_process(q[0])
        x=user(d,20)
        self.denied(d.bind,x,h,va,synced=True)
        self.denied(d.submit,q,h,va)
        self.denied(d.submit,x,h,va)

    def test_owner_exit_in_flight(self):
        d,o,q,a=self.d,self.o,self.q,self.a
        h=d.grant(o,a,q)
        d.bind(q,h,va,synced=True)
        t=d.submit(q,h,va)
        d.exit_process(o[0])
        self.assertEqual(d.reap(invalidated=True),0)
        self.denied(allocate,d,q,1,mapping)
        d.complete(t)
        self.denied(d.submit,q,h,va)
        self.denied(d.reap,invalidated=False)
        self.assertEqual(d.reap(invalidated=True),1)
        self.assertEqual(d.reap(invalidated=True),0)

    def test_id_reuse_and_stale_grants(self):
        d,o,q,a=self.d,self.o,self.q,self.a
        h=d.grant(o,a,q)
        d.close(o,a)
        self.denied(d.close,o,a)
        d.reap(invalidated=True)
        b=allocate(d,o,1,mapping)
        d.bind(o,b,va,synced=True)
        self.assertEqual(a.slot,b.slot)
        self.denied(d.submit,o,a,va)
        self.denied(d.bind,q,h,va,synced=True)
        d.complete(d.submit(o,b,va))

    def test_old_binding_not_authority(self):
        d,o,q,a=self.d,self.o,self.q,self.a
        h=d.grant(o,a,q)
        d.bind(q,h,va,synced=True)
        d.revoke(o,a,h)
        h2=d.grant(o,a,q)
        self.denied(d.submit,q,h2,va)
        self.denied(d.bind,q,h2,va,synced=True)
        d.reap(invalidated=True)
        d.bind(q,h2,va,synced=True)
        d.complete(d.submit(q,h2,va))
