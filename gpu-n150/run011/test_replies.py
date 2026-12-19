from pathlib import Path
import sys,unittest
from dataclasses import replace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run010'))
from test_lease10 import make,activate,close,finish,RESTORE,user


def drained(owner='plane'):
    l,p,a,b,row=make(owner=(owner,))
    activate(l)
    l.stop()
    close(l,a,b)
    return l


def steps(l):
    orig=l.hand.journal.original
    for stage in RESTORE[:2]+l.hand.pending+tuple(reversed(l.chain.pending))+RESTORE[2:]:
        yield stage,{'gop_verified':orig,'brightness_verified':orig.duty}.get(stage,True)


class Replies(unittest.TestCase):
    def test_retention_and_fresh_retry_all_steps(self):
        for owner in ('plane','composition'):
            l=drained(owner)
            seq=list(steps(l))
            self.assertEqual(len(seq),15)
            for i,(stage,v) in enumerate(seq):
                with self.subTest(stage=stage,owner=owner):
                    before=l._snapshot()
                    self.assertIsNone(l.claim(seq[(i+1)%15][0]))
                    bad=l.claim(stage)
                    with self.assertRaises(ValueError):l.release(bad,False)
                    with self.assertRaises(ValueError):l.release(bad,v)
                    cancelled=l.claim(stage)
                    l.cancel_request()
                    with self.assertRaises(ValueError):l.release(cancelled,v)
                    old=l.claim(stage)
                    other=l.claim(stage)
                    with self.assertRaises(ValueError):l.release(old,v)
                    with self.assertRaises(ValueError):l.release(other,v)
                    with self.assertRaises(ValueError):l.release(replace(l.claim(stage)),v)
                    self.assertEqual(before,l._snapshot())
                    self.assertTrue(l.hand.journal.held)
                    current=l.claim(stage)
                    l.release(current,v)
                    with self.assertRaises(ValueError):l.release(current,v)
            self.assertEqual(l.owner,'restored in memory')
            self.assertFalse(l.hand.journal.held)
            self.assertIsNone(l.claim('writers_drained'))

    def test_pending_both_signal_orders(self):
        for signals in (('idle','render'),('render','idle')):
            l,p,a,b,row=make()
            activate(l)
            saved=[l.claim(k) for k,v in steps(l)]
            self.assertEqual(saved,[None]*15)
            t=p.submit(*row)
            p.decoded(t)
            p.present(t,b,1,row[3])
            l.stop()
            for signal in signals:
                self.assertIsNone(l.claim('writers_drained'))
                p.signal(t,signal)
            p.retire(t,invalidated=True)
            l.device.close_file(*a[:2])
            old=l.claim('writers_drained')
            close(l,a,b)
            for reply in saved+[old]:
                with self.assertRaises(ValueError):l.release(reply,True)
            finish(l)
            self.assertEqual(l.owner,'restored in memory')

    def test_foreign_lease_and_interleaved_client(self):
        for i in range(15):
            l=drained()
            for j,(stage,v) in enumerate(steps(l)):
                req=l.claim(stage)
                if i==j:
                    d=l.device
                    x=user(d,42)
                    d.exit_process(x[0])
                    with self.assertRaises(ValueError):l.release(req,v)
                    self.assertEqual(l.hand.journal.steps,())
                    self.assertTrue(l.hand.journal.held)
                    break
                l.release(req,v)
            foreign=drained()
            l.claim('writers_drained')
            with self.assertRaises(ValueError):l.release(foreign.claim('writers_drained'),True)
            finish(l)
            self.assertEqual(l.owner,'restored in memory')
