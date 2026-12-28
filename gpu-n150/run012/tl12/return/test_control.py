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

    def test_two_live_frames(self):
        row=dict(ok=True,running=True,mode='cold',observations=['console-session','os','kernel'],
                 live_first_frames=1,session_frames=2,screen={'pixel-shell':2},
                 pre_ocr_pairs=1,raster_pairs=1,last_pair_ms=470,confirmed_pre_ocr_pair=True)
        cc.live_session(row)
        for extra in ({'live_first_frames':0},{'live_first_frames':None},
                      {'live_first_frames':True},{'live_first_frames':2},
                      {'screen':{'pixel-shell':1}},{'session_frames':1},
                      {'running':False},{'ok':False},{'observations':['login']},
                      {'last_pair_ms':449},{'last_pair_ms':3001},{'last_pair_ms':True},
                      {'pre_ocr_pairs':0},{'raster_pairs':2},{'raster_pairs':True},
                      {'raster_pairs':0},{'confirmed_pre_ocr_pair':False}):
            with self.assertRaises(ValueError):
                cc.live_session({**row,**extra})

    def test_watch_counts(self):
        row=dict(mode='cold',watch_frames=2,watch_pairs=1,pre_ocr_pairs=1,last_pair_ms=470)
        cc.pair_counts(row)
        cc.pair_counts(dict(mode='cold',watch_frames=0))
        for extra in ({'watch_pairs':2},{'watch_frames':0},{'pre_ocr_pairs':0},
                      {'watch_pairs':True},{'watch_frames':-1},{'mode':'after-kernel'}):
            with self.assertRaises(ValueError):
                cc.pair_counts({**row,**extra})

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
