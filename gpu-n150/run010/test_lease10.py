import unittest
from dataclasses import replace
from lease10 import Lease,Chain,reservations,FRAME
from dsi10 import parse
from test_dsi10 import fixture,entries
from display9 import Handover,CHECKS,RESTORE,Journal
from test_recovery import setup
from test_video9 import scene
from test_safety import screen,regions,fb,user,PAGE


CORNERS=((1199,0),(1199,1919),(0,0),(0,1919))


def make(turn=3,observed=CORNERS,owner=('plane',)):
    route=parse(fixture(entries(turn=turn),256),None)
    g=Chain(route)
    for stage in g.order:g.receive(g.request())
    p,a,b,rows=scene()
    backup=setup().original
    h=Handover(Journal(route.panel.profile,backup,session=p.queue),p)
    return Lease(g,h,screen,regions,owner,observed=observed),p,a,b,rows[0]


def activate(l,fail=None):
    for k in CHECKS:
        v={'firmware_readout':l.hand.journal.original,'surface_latched':l.snapshot,
           'first_frame':l.snapshot,'brightness_readback':l.snapshot}.get(k,True)
        l.adopt(k,False if k==fail else v)


def close(l,a,b):
    d=l.device
    for who in a,b:
        if who[0] in d.processes:d.exit_process(who[0])
    d.reap(invalidated=True)


def finish(l,fail=-1):
    b=l.hand.journal.original
    steps=RESTORE[:2]+l.hand.pending+tuple(reversed(l.chain.pending))+RESTORE[2:]
    for i,k in enumerate(steps):
        l.release(l.claim(k),False if fail==i else
                  {'gop_verified':b,'brightness_verified':b.duty}.get(k,True))


class Boot(unittest.TestCase):
    def test_orientation_requires_independent_corners(self):
        for turn in (0,1,2):
            with self.assertRaisesRegex(ValueError,'mount'):make(turn)
        for corners in (None,(),CORNERS[:3],CORNERS[::-1],((1199.0,0),)+CORNERS[1:]):
            with self.assertRaises(ValueError):make(observed=corners)
        for i in range(4):
            with self.assertRaises(ValueError):make(observed=CORNERS[:i]+((1200,0),)+CORNERS[i+1:])
        for owner in ((),('rotfb',),('composition','plane'),('plane','plane')):
            with self.assertRaises(ValueError):make(owner=owner)
        for owner in (('composition',),('plane',)):
            l,p,a,b,row=make(owner=owner)
            activate(l)
            l.stop()
            close(l,a,b)
            finish(l)
            self.assertEqual(l.owner,'restored in memory')

    def test_adjacent_and_overlaps(self):
        self.assertEqual(len(screen.backing),2250)
        for offset in (-PAGE,FRAME):
            extra=('firmware',replace(fb,start=fb.start+offset,length=PAGE))
            reservations(screen,regions+(extra,))
        for offset in (-PAGE,0,FRAME-PAGE):
            extra=('firmware',replace(fb,start=fb.start+offset,length=2*PAGE))
            with self.assertRaisesRegex(ValueError,'overlap'):reservations(screen,regions+(extra,))
        for k,r in regions:
            with self.assertRaises(ValueError):reservations(screen,regions+(('foreign',r),))
            with self.assertRaises(ValueError):reservations(screen,regions+((k,r),))

    def test_adoption_boundaries(self):
        for k in CHECKS:
            l,p,a,b,row=make()
            with self.assertRaises(ValueError):activate(l,k)
            self.assertEqual(l.owner,'retained')
            with self.assertRaises(ValueError):p.submit(*row)
            close(l,a,b)
            finish(l)
            self.assertEqual(l.owner,'restored in memory')

    def test_release_boundaries(self):
        for i in range(15):
            l,p,a,b,row=make()
            activate(l)
            self.assertEqual(l.owner,'model')
            l.stop()
            close(l,a,b)
            with self.assertRaises(ValueError):finish(l,i)
            self.assertTrue(l.hand.journal.held)
            self.assertEqual(l.owner,'retained')
            with self.assertRaises(ValueError):p.submit(*row)

    def test_last_close_and_busy(self):
        l,p,a,b,row=make()
        activate(l)
        t=p.submit(*row)
        p.decoded(t)
        p.present(t,b,1,row[3])
        l.stop()
        l.device.close_file(*a[:2])
        for event in ('render','idle'):
            with self.assertRaises(ValueError):finish(l)
            p.signal(t,event)
        p.retire(t,invalidated=True)
        with self.assertRaises(ValueError):finish(l)
        l.device.close_file(*b[:2])
        l.device.reap(invalidated=True)
        finish(l)
        self.assertEqual(l.owner,'restored in memory')

    def test_timeout_and_reallocation(self):
        l,p,a,b,row=make()
        activate(l)
        p.submit(*row)
        l.stop()
        d=l.device
        d.timeout()
        old=l.claim('writers_drained')
        d.exit_process(a[0])
        d.exit_process(b[0])
        for field in ('decoder_stopped','renderer_stopped','scanout_stopped','invalidated'):
            opts=dict(decoder_stopped=True,renderer_stopped=True,scanout_stopped=True,invalidated=True)
            opts[field]=False
            with self.assertRaises(ValueError):p.recover(**opts)
            with self.assertRaises(ValueError):finish(l)
            self.assertTrue(d.maps and d.fences and d.quarantined)
        p.recover(decoder_stopped=True,renderer_stopped=True,scanout_stopped=True,invalidated=True)
        d.reap(invalidated=True)
        with self.assertRaises(ValueError):l.release(old,True)
        finish(l)
        self.assertEqual(l.owner,'restored in memory')

    def test_new_client_between_proofs(self):
        l,p,a,b,row=make()
        activate(l)
        l.stop()
        close(l,a,b)
        old=l.claim('scanout_stopped')
        l.release(l.claim('writers_drained'),True)
        other=user(l.device,42)
        l.device.exit_process(other[0])
        with self.assertRaises(ValueError):l.release(old,True)
        with self.assertRaises(ValueError):l.release(l.claim('scanout_stopped'),True)
        self.assertFalse(l.hand.journal.steps)
        finish(l)
        self.assertEqual(l.owner,'restored in memory')

    def test_reset_after_detach(self):
        l,p,a,b,row=make()
        activate(l)
        l.stop()
        close(l,a,b)
        for k in RESTORE[:2]+l.hand.pending+tuple(reversed(l.chain.order)):
            l.release(l.claim(k),True)
        self.assertEqual(l.chain.state,'released')
        l.device.timeout()
        l.device.recover(True,True)
        with self.assertRaises(ValueError):l.release(l.claim('tlb_invalidated'),True)
        self.assertEqual(l.chain.pending,list(l.chain.order))
        finish(l)
        self.assertEqual(l.owner,'restored in memory')

    def test_shared_chain(self):
        l,p,a,b,row=make()
        q,_,_,_=scene()
        h=Handover(Journal(l.chain.route.panel.profile,setup().original,session=q.queue),q)
        with self.assertRaises(ValueError):
            Lease(l.chain,h,screen,regions,('composition',),observed=CORNERS)
        self.assertFalse(h.journal.held)
        with self.assertRaises(ValueError):l.chain.cancel(l.chain.ticket)
        activate(l)
        l.stop()
        with self.assertRaises(ValueError):l.chain.undo(l.chain.ticket,'connector',True)
        close(l,a,b)
        finish(l)
        self.assertEqual(l.owner,'restored in memory')

    def test_snapshot_identity(self):
        class Alias:
            def __eq__(self,v):return True
        for change in (dict(binding=Alias()),dict(owner=(Alias(),)),dict(raster=Alias())):
            l,p,a,b,row=make()
            l.snapshot=replace(l.snapshot,**change)
            with self.assertRaises(ValueError):activate(l)
            self.assertEqual(l.owner,'retained')
            self.assertFalse(p.accepting)
            close(l,a,b)
            finish(l)
