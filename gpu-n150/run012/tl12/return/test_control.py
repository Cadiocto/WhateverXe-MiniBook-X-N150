# SPDX-License-Identifier: MIT
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_control as cc


class Accounting(unittest.TestCase):
    def setUp(self):
        self.row=dict(screen={'stripe-cause-height':2,'stripe-cause-ocr-empty':3,
                              'stripe-unavailable':5},running=True,single_overlay=True,
                      seconds=125.3,stripe_last_unavailable={'reason':'height',
                          'height':3,'background_permille':980},
                      last_geometry={'width':1024,'height':768,
                          'bands':[dict(width=40,height=3,gap=0)]})

    def test_accounting(self):
        self.assertEqual(cc.check(self.row),(5,{'height':2,'ocr-empty':3}))
        for extra in ({'stripe-cause-foreign':1},{'stripe-cause-height':True},
                      {'stripe-cause-height':-1},{'stripe-unavailable':False},
                      {'stripe-cause-height':1.0},{'stripe-unavailable':6}):
            row=deepcopy(self.row)
            row['screen'].update(extra)
            with self.assertRaises(ValueError):
                cc.check(row)
        with self.assertRaises(ValueError):
            cc.unique([('stripe-cause-height',1),('stripe-cause-height',2)])

    def test_stage(self):
        for extra in ({'reason':'read'},{'height':6},{'width':321},{'extra':0},
                      {'background_permille':1001},{'reason':'ocr-empty'}):
            row=deepcopy(self.row)
            row['stripe_last_unavailable'].update(extra)
            with self.assertRaises(ValueError):
                cc.check(row)
        self.row['stripe_last_unavailable'].update(reason='ocr-empty',height=10,width=120)
        self.assertEqual(cc.check(self.row)[0],5)

    def test_clock_and_vm(self):
        for extra in ({'seconds':float('nan')},{'seconds':False},{'running':1},
                      {'single_overlay':False},{'running':None}):
            row=deepcopy(self.row)
            row.update(extra)
            with self.assertRaises(ValueError):
                cc.check(row)
        for extra in ({'gap':768},{'height':769},{'width':1025},{'extra':0}):
            row=deepcopy(self.row)
            row['last_geometry']['bands'][0].update(extra)
            with self.assertRaises(ValueError):
                cc.check(row)


if __name__=='__main__':
    unittest.main()
