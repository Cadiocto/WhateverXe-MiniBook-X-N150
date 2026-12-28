# SPDX-License-Identifier: MIT
import io
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames


def run(rows):
    return frames.metrics(io.StringIO(','.join(frames.FIELDS) + '\n' + '\n'.join(rows)))


class Timing(unittest.TestCase):
    def setUp(self):
        self.rows = [
            '31,5,50,21,Flip,0,12000,57000,15000,3,3,40000,40005',
            '31,5,51,22,Skip,16000,22000,18000,25000,4,0,80000,83000',
            '31,5,51,23,Copy,24000,54000,56500,55000,5,4,120000,119990',
        ]

    def test_idle_may_precede_complete(self):
        m = run(self.rows)
        self.assertEqual((m['submitted'], m['modes']['Skip'], m['completed_non_skip']), (3,1,2))
        self.assertEqual(m['absolute_av_us']['maximum'], 10)
        self.assertEqual(m['audio_minus_video_us']['minimum'], -10)
        self.assertEqual(m['non_skip_interval_ust_us']['p95'], 40000)
        self.assertEqual(m['lateness_msc']['maximum'], 1)
        self.assertEqual(m['submit_to_idle_us']['maximum'], 57000)
        self.assertEqual(m['submit_to_complete_us']['p50'], 12000)
        self.assertEqual(m['hardware'], 'UNVERIFIED')

    def test_desktop(self):
        m = run([row.rsplit(',', 2)[0] + ',,' for row in self.rows])
        self.assertIsNone(m['absolute_av_us'])
        self.assertEqual(m['scanout'], 'UNVERIFIED')

    def test_reject(self):
        for k, bad in enumerate(('32', '6', '50', '22', 'Other', '21000', '23999', '',
                                 '24000', '3', '6', '79999', '')):
            row = self.rows[-1].split(',')
            row[k] = bad
            with self.subTest(field=frames.FIELDS[k]), self.assertRaises(ValueError):
                run(self.rows[:-1]+[','.join(row)])
        for rows in ([], self.rows[:-1]+[self.rows[-1]+',0']):
            with self.assertRaises(ValueError):
                run(rows)


if __name__ == '__main__':
    unittest.main()
