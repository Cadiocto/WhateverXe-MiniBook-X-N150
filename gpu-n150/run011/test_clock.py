from pathlib import Path
import json,sys,unittest
from fractions import Fraction
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run010'))
from test_timing10 import screen,segments
from timing10 import measure

RATES=((24,1),(25,1),(30,1),(50,1),(60,1),(24000,1001),(30000,1001),(60000,1001))


def run(n,d,length):
    period=Fraction(1000000*d,n)
    raw=[round(i*period) for i in range(length+1)]
    def metric(samples):
        return measure(dict(fps=[n,d],frame_us=samples),dict(wall_us=samples[-1],total=length))
    delayed=raw[:]
    delayed[length//2]+=10000
    drift=[t+i//20 for i,t in enumerate(raw)]
    return dict(ideal=metric(raw),spike=metric(delayed),slow=metric(drift))


class Rounding(unittest.TestCase):
    def test_long_and_short(self):
        for n,d in RATES:
            for length in (120,36000):
                data=run(n,d,length)
                ideal=data['ideal']
                self.assertTrue(ideal['cadence_ok'] and ideal['tail_within_resolution'])
                self.assertEqual(ideal['late_intervals'],0)
                self.assertEqual(data['spike']['late_intervals'],1)
                self.assertFalse(data['spike']['cadence_ok'])
                self.assertGreater(data['slow']['late_phase_samples'],0)
                self.assertFalse(data['slow']['cadence_ok'])
                self.assertEqual(len(ideal['raw_interval_us']),length)

    def test_damage_and_loss(self):
        for n,d in RATES:
            for loss in ([1,0],[0,1]):
                a,b=segments()
                for r in a,b:
                    frames=round(n/d)
                    r.update(fps=[n,d],video=[[0,0,0],[frames,0,0]],
                             frame_us=[round(Fraction(1000000*d*j,n)) for j in range(frames+1)])
                    r['cpu_us'][-1][0]=r['frame_us'][-1]
                b['video'][-1][-2:]=loss
                self.assertFalse(screen(a,b)['clean'])

    def test_one_tick_does_not_accumulate(self):
        d=run(25,1,36000)['slow']
        self.assertEqual(d['late_intervals'],0)
        self.assertGreater(d['end_phase_ticks'],1)


if __name__=='__main__':
    print(json.dumps({f'{n}/{d}':run(n,d,36000) for n,d in RATES},sort_keys=True))
