"""A missing RUN006 group must prevent sealing even with green runner outcomes."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

from sdk import PROBES

GPU = Path(__file__).resolve().parents[1]
GROUPS = ('typed-snapshots','bo-lifetime','type-contract','stack-inventory',
          'typed-sanitizers','lifetime-sanitizers')


class Ledger(unittest.TestCase):
    def seal(self, missing='', failed='', fewer=False, second=False):
        with tempfile.TemporaryDirectory() as work:
            w = Path(work)
            e = w/'evidence'
            (e/'isolated').mkdir(parents=True)
            (w/'outputs').mkdir()
            (w/'request.json').write_text(json.dumps({'stage':'R6-R02' if second else 'R6-R01'}))
            if second:
                (e/'clients.json').write_text('{}')
            shutil.copyfile(w/'request.json',e/'request.json')
            for name in ['seal.py','pins.json','request_input.py']:
                shutil.copyfile(GPU/'ci'/name,w/name)
            (e/'guest.exit').write_text('complete\t0')
            (e/'collect.exit').write_text('0')
            (e/'vm-proof.json').write_text('{}')
            (e/'version-proof.json').write_text('{}')
            (e/'isolated/comparison.json').write_text('{"headless":{},"display":{}}')
            (e/'stack.json').write_text(json.dumps({k:{} for k in PROBES if not fewer or k!='egl'}))
            (e/'inspection.json').write_text(json.dumps({str(k):{'result':'PASS'} for k in range(6)}))
            previous = json.loads((GPU/'evidence/run005/R5-R02.json').read_text())
            steps = dict(previous['control']['status']['steps'])
            self.assertEqual(len(steps),33)
            steps.update(dict.fromkeys(GROUPS,'0'))
            if second:
                steps['staged-clients']='0'
            (e/'steps.tsv').write_text(''.join(f'{k}\t{1 if k==failed else 0}\n'
                                                for k in steps if k!=missing))
            env = dict(os.environ,**{k+'_OUTCOME':'success' for k in ('PREPARE','VM','HOSTED','INSPECT')})
            p = sp.run([sys.executable,'-B','seal.py'],cwd=w,env=env,stdout=sp.DEVNULL)
            ok = json.loads((e/'status.json').read_text())['execution']=='PASS'
            self.assertEqual(ok,p.returncode==0)
            self.assertEqual(ok,(w/'outputs/manifest.json').exists())
            return ok

    def test_complete(self):
        self.assertTrue(self.seal())

    def test_each_new_group_required(self):
        for key in GROUPS:
            with self.subTest(key=key):
                self.assertFalse(self.seal(missing=key))
                self.assertFalse(self.seal(failed=key))

    def test_short_inventory(self):
        self.assertFalse(self.seal(fewer=True))

    def test_new_variant_requires_clients(self):
        self.assertTrue(self.seal(second=True))
        self.assertFalse(self.seal(second=True,missing='staged-clients'))
        self.assertFalse(self.seal(second=True,failed='staged-clients'))


if __name__=='__main__':
    unittest.main()
