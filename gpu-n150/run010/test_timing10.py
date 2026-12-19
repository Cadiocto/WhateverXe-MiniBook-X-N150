import unittest
from timing10 import screen
from test_playback import pair


def segments():
    a,b=pair()
    for r in a,b:
        r.update(fps=[25,1],video=[[0,0,0],[25,0,0]],frame_us=list(range(0,1000001,40000)),
                 bit_depth=10,pixel_format='P010',settings_sha256='e'*64,stream_sha256='2'*64)
    return a,b


class Timing(unittest.TestCase):
    def test_clients(self):
        for codec in ('H264','HEVC','VP9','AV1'):
            for client in ('browser','player'):
                a,b=segments()
                for r in a,b:r.update(codec=codec,client=client,bit_depth=8,pixel_format='NV12')
                result=screen(a,b)
                self.assertEqual(result['trial']['interval_us'],dict(p50=40000,p95=40000,p99=40000))
                self.assertTrue(result['clean'] and result['cpu_lower'])
                self.assertEqual(result['gpu_execution'],'UNVERIFIED')

    def test_loss_and_lateness(self):
        a,b=segments()
        b['video'][-1][-2:]=[1,2]
        b['frame_us'][4]+=10000
        b['cpu_us'][-1][1]=2000000
        result=screen(a,b)
        self.assertFalse(result['clean'] or result['cpu_lower'] or result['trial']['tail_within_period'])
        self.assertEqual(result['trial']['interval_us'],dict(p50=40000,p95=40000,p99=50000))

    def test_excess_rate(self):
        a,b=segments()
        for r in a,b:r.update(refresh=[24,1])
        self.assertEqual(screen(a,b)['presentation'],'SEPARATE')

    def test_reject(self):
        for k,v in [('stream_sha256','3'*64),('settings_sha256','4'*64),('pixel_format','NV12'),
                    ('bit_depth',10.0),('frame_us',[0,1]),('frame_us',[0]*25+[1000000])]:
            a,b=segments()
            b[k]=v
            with self.assertRaises(ValueError):screen(a,b)
        a,b=segments()
        for r in a,b:r.update(fps=[30,1])
        with self.assertRaises(ValueError):screen(a,b)
