import sys,unittest
from pathlib import Path
from dataclasses import replace
from fractions import Fraction
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run011'))
from test_dsi11 import bound,agree,CHECKS,UP,DOWN,close,finish
from display9 import UNDO
from timing10 import measure
from test_clock import RATES

class Stop(unittest.TestCase):
    def test_partial(self):
        for mode in ('plane','composition'):
            for direct in (True,False):
                for i,k in enumerate(CHECKS):
                    x,a,b=bound(mode)
                    l=x.lease
                    for _ in CHECKS[:i]:agree(x,x.observe())
                    q=x.observe()
                    (l.stop if direct else x.cancel)()
                    self.assertTrue(x.closed and x.current is None and l.hand.journal.held)
                    if k in UNDO:self.assertEqual(l.hand.required[0],UNDO[k])
                    self.restored(x,a,b,q)
    def restored(self,x,a,b,q):
        l=x.lease
        for dup in (q,replace(q)):
            with self.assertRaisesRegex(ValueError,'late reply'):agree(x,dup)
        close(l,a,b)
        finish(l)
        with self.assertRaises(ValueError):agree(x,q)
        with self.assertRaises(ValueError):x.cancel()
        self.assertEqual(l.owner,'restored in memory')
        self.assertFalse(l.hand.journal.held)

    def test_pwm_and_queue_change(self):
        for mode in ('plane','composition'):
            for fault in ('stop','queue','cancel','generation'):
                x,a,b=bound(mode)
                for _ in CHECKS:agree(x,x.observe())
                for k in UP:agree(x,x.commit_delay(k))
                q=x.brightness(12345)
                l=x.lease
                if fault=='stop':l.stop()
                elif fault=='cancel':x.cancel()
                else:
                    if fault=='queue':l.device.sequence+=1
                    else:l.device.generation+=1
                    with self.assertRaisesRegex(ValueError,'readback conflict'):agree(x,q)
                self.assertIsNone(l.hand.journal.pending)
                self.restored(x,a,b,q)

class Timing(unittest.TestCase):
    def test_endpoints(self):
        for sign in (-1,1):
            for change in (1,2):
                times=[i*40000 for i in range(121)]
                times[25]+=sign*change
                r=measure(dict(frame_us=times,fps=[25,1]),dict(wall_us=times[-1],total=120))
                self.assertEqual(r['cadence_ok'],change==1)
                self.assertEqual(r['max_interval_error_ticks'],change)
                self.assertEqual(r['late_intervals'],r['early_intervals'])
                self.assertEqual(r['early_phase_samples'],int(change>1 and sign<0))
    def test_both_signs(self):
        for n,d in RATES:
            period=Fraction(1000000*d,n)
            for sign in (-1,1):
                times=[round(i*period)+sign*(i//20) for i in range(36001)]
                r=measure(dict(frame_us=times,fps=[n,d]),dict(wall_us=times[-1],total=36000))
                self.assertFalse(r['cadence_ok'])
                self.assertEqual(r['peak_lead_ticks' if sign<0 else 'peak_lag_ticks'],1800*r['ticks_per_us'])
                self.assertEqual(r['raw_frame_us'],times)
