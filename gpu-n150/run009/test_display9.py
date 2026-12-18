from dataclasses import replace
import unittest
from display9 import Handover,CHECKS,UNDO,Journal,RESTORE
from test_recovery import setup
from test_video9 import scene,empty


def new():
    p,a,b,rows=scene()
    backup=setup()
    j=Journal(backup.profile,backup.original,session=p.queue)
    return Handover(j,p),p,a,b,rows[0]


def check(h,t,s,step):
    data={'firmware_readout':h.journal.original,'surface_latched':s,
          'first_frame':s,'brightness_readback':s}
    h.check(t,step,data.get(step,True))


def release(h,t):
    b=h.journal.original
    for step in RESTORE[len(h.journal.steps):2]+h.pending+RESTORE[max(2,len(h.journal.steps)):]:
        h.release(t,step,{'gop_verified':b,'brightness_verified':b.duty}.get(step,True))


class Display(unittest.TestCase):
    def test_partial(self):
        for i,k in enumerate(CHECKS):
            h,p,a,b,r=new()
            t,s=h.begin(('plane',))
            for stage in CHECKS[:i]:check(h,t,s,stage)
            with self.assertRaises(ValueError):h.check(t,k,False)
            self.assertEqual(h.pending,tuple(UNDO[n] for n in reversed(CHECKS[:i+1]) if n in UNDO))
            self.assertTrue(h.journal.held)
            with self.assertRaises(ValueError):p.submit(*r)
            p.device.close(a,r[1])
            p.device.reap(invalidated=True)
            release(h,t)
            self.assertTrue(h.done)
            self.assertFalse(h.journal.held)
            with self.assertRaises(ValueError):h.begin(('plane',))
            with self.assertRaises(ValueError):h.release(t,RESTORE[0],True)

    def test_lost_release(self):
        for i in range(len(UNDO)):
            h,p,a,b,r=new()
            t,s=h.begin(('composition',))
            for k in CHECKS:check(h,t,s,k)
            h.stop(t)
            p.device.close(a,r[1])
            p.device.reap(invalidated=True)
            for k in RESTORE[:2]+h.pending[:i]:h.release(t,k,True)
            pending=h.pending
            with self.assertRaises(ValueError):h.release(t,pending[0],False)
            with self.assertRaises(ValueError):h.release(t,RESTORE[2],True)
            self.assertEqual(h.pending,pending)
            self.assertTrue(h.journal.held)
            release(h,t)
            self.assertTrue(h.done)

    def test_identity(self):
        for field in [dict(owner=('rotfb','plane')),dict(binding=object()),dict(duty=0),
                      dict(raster=(1920,1200,7680,32)),dict(period=1234)]:
            h,p,a,b,r=new()
            for bad in (('rotfb',),('composition','plane'),(),('plane','plane')):
                with self.assertRaises(ValueError):h.begin(bad)
            t,s=h.begin(('plane',))
            with self.assertRaises(ValueError):h.check(object(),CHECKS[0],True)
            for k in CHECKS[:4]:check(h,t,s,k)
            with self.assertRaises(ValueError):h.check(t,CHECKS[4],replace(s,**field))
            self.assertFalse(p.accepting)
            self.assertEqual(h.state,'retained')

    def test_drain(self):
        for phase in ('decoding','ready','render','timeout'):
            h,p,a,b,r=new()
            t,s=h.begin(('plane',))
            for k in CHECKS:check(h,t,s,k)
            v=p.submit(*r)
            if phase!='decoding':p.decoded(v)
            if phase in ('render','timeout'):p.present(v,b,1,r[3])
            if phase=='timeout':p.device.timeout()
            h.stop(t)
            p.device.exit_process(a[0])
            p.device.exit_process(b[0])
            for k in RESTORE[:2]:h.release(t,k,True)
            with self.assertRaises(ValueError):h.release(t,h.pending[0],True)
            self.assertFalse(h.journal.steps)
            if phase=='timeout':
                p.recover(decoder_stopped=True,renderer_stopped=True,scanout_stopped=True,invalidated=True)
                p.device.reap(invalidated=True)
            else:
                if phase=='decoding':p.decoded(v)
                if phase=='render':
                    p.signal(v,'idle')
                    p.signal(v,'render')
                p.retire(v,invalidated=True,discard=phase!='render')
            empty(self,p)
            release(h,t)
            self.assertEqual(h.state,'fallback')
            self.assertEqual(h.journal.applied,h.journal.original.duty)

    def test_generation(self):
        h,p,a,b,r=new()
        t,s=h.begin(('plane',))
        for k in CHECKS:check(h,t,s,k)
        h.stop(t)
        p.device.close(a,r[1])
        p.device.reap(invalidated=True)
        for k in RESTORE[:2]+h.pending:h.release(t,k,True)
        p.device.timeout()
        p.recover(decoder_stopped=True,renderer_stopped=True,scanout_stopped=True,invalidated=True)
        with self.assertRaises(ValueError):h.release(t,RESTORE[2],True)
        self.assertEqual(len(h.pending),len(UNDO))
        self.assertTrue(h.journal.held)
        release(h,t)
        self.assertTrue(h.done)
