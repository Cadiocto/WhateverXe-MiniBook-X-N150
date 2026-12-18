import unittest
from metrics import segment


class Measurement(unittest.TestCase):
    def setUp(self):
        base=dict(source='synthetic',continuous=True,logical_cpus=4,
                  cpu_us=[[2000,300],[102000,150300]])
        self.ui=dict(base,kind='ui',every_vblank=True,
                     present=[[5000,44],[20000,45],[50000,47],[65000,48]])
        self.video=dict(base,kind='video',video=[[100,10,1],[190,11,1],[200,12,2]])

    def test_ui_percentiles_and_cpu(self):
        v=segment(self.ui)
        self.assertEqual(v['interval_us'],dict(p50=15000,p95=30000,p99=30000))
        self.assertEqual((v['missed_updates'],v['missed_percent']),(1,25))
        self.assertEqual((v['cpu_one_core_percent'],v['cpu_machine_percent']),(150,37.5))

    def test_video_denominator(self):
        v=segment(self.video)
        self.assertEqual((v['total'],v['dropped'],v['corrupt'],v['dropped_percent']),(100,2,1,2))
        self.assertNotIn('missed_updates',v)
        self.assertEqual(v['source'],'synthetic')

    def test_bad_segment(self):
        for values in (dict(continuous=False),dict(logical_cpus=True),dict(every_vblank=False),
                       dict(cpu_us=[[5,6],[4,7]]),dict(cpu_us=[[1,90],[2,1]]),
                       dict(present=[[1,2],[3,2]]),dict(present=[[1,2],[1,3]]),
                       dict(present=[[1,2],[3,0]]),dict(present=[[1,2]])):
            with self.assertRaises(ValueError):
                segment(dict(self.ui,**values))

    def test_video_discontinuity(self):
        for rows in ([[0,0],[1,1]],[[0,0,0],[0,0,0]],[[20,0,0],[21,2,0]],[[100,8,2],[101,7,3]],
                     [[0,0,0],[5,0,6]],[[0,0,0],[1,0,False]]):
            with self.assertRaises(ValueError):
                segment(dict(self.video,video=rows))
