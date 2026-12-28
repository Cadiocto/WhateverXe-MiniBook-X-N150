# SPDX-License-Identifier: MIT
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import return_review as rr

HERE=Path(__file__).resolve().parents[1]
def fixture():
    # Build an in-memory positive control. Archived v3 lacks QMP receipts.
    data=rr.rv.obj((HERE/'recovery/preflight/evidence/return.json').read_bytes())
    for row in data['runs']:
        row['running']=True
        if row['mode']=='cold':
            row.update(observations=['console-session','kernel','loader','os'],
                       session_frames=2,screen={'tail1-shell':1,'tail2-shell':1})
    return data


class ReturnProof(unittest.TestCase):
    def test_artifacts_without_proof(self):
        for p in (HERE/'recovery/preflight/evidence/return.json',
                  *(HERE/f'evidence/return-{n}.json' for n in (4,5,6,7,8,9))):
            with self.subTest(p=p),self.assertRaises(ValueError):
                rr.check(rr.rv.obj(p.read_bytes()))

    def test_each_phase(self):
        data=fixture()
        self.assertEqual(rr.check(data),'OVMF_STOCK_ONLY')
        for index,row in enumerate(data['runs']):
            for field,bad in (('running',False),('ok',1),('single_overlay',False),
                              ('firmware','SeaBIOS'),('id','another'),
                              ('prompt_refresh',True),
                              ('observations',sorted(row['observations']+['panic']))):
                changed=deepcopy(data)
                changed['runs'][index][field]=bad
                with self.subTest(id=index,field=field),self.assertRaises(ValueError):
                    rr.check(changed)

    def test_consecutive_prompts(self):
        for field,bad in (('session_frames',1),('session_frames',True),
                          ('screen',{}),('screen',{'tail1-shell':1}),
                          ('observations',['kernel','os']),('observations',['login','os'])):
            changed=fixture()
            changed['runs'][0][field]=bad
            with self.subTest(field=field),self.assertRaises(ValueError):
                rr.check(changed)

    def test_environment(self):
        for field in ('base_unchanged','network','physical_gpu','candidate_installed',
                      'uefi_path','efi_partition','image','status','runs'):
            data=fixture()
            data[field]=[] if field=='runs' else not data[field]
            with self.subTest(field=field),self.assertRaises(ValueError):
                rr.check(data)


if __name__=='__main__':
    unittest.main()
