"""Synthetic input only. Checks privacy and drift, never qualifies an actual BE."""
from copy import deepcopy
from io import StringIO
import json
import runpy
import unittest
from pathlib import Path

here = Path(__file__).resolve().parent
r = runpy.run_path(str(here/'review.py'))
base = here.parents[1]
legacy = runpy.run_path(str(base/'recovery12.py'))

def check(rec):
    return r['review'](StringIO(json.dumps(rec)))

def frame(i):
    trial = i == 1
    default = 'pool-token/container/existing-default'
    root = 'pool-token/container/separate-disposable' if trial else default
    rows = ['existing-default;00000000-0000-0000-0000-000000000001;' +
            ('R;;' if trial else 'NR;/;') + '41;static;9000',
            'separate-disposable;00000000-0000-0000-0000-000000000002;' +
            ('N;/;' if trial else ';;') + '93;static;9001']
    mounts = [['/', 'zfs', root, 'rw']]
    if not trial:
        mounts.append(['/export/home','zfs','pool-token/shared','rw'])
    return dict(be='\n'.join(rows), selection='clear', root=root, bootfs=default,
                mounts=mounts, session='%032x' % (i+1),
                hash=dict(dict.fromkeys(r['TRACK'], 'a'*64), rotfb=r['ROTFB']))

class TestRecords(unittest.TestCase):
    def setUp(self):
        self.data = {phase:frame(i) for i,phase in enumerate(r['PHASES'])}

    def reject(self, data):
        result = check(data)
        self.assertIn('error', result)
        self.assertEqual(result['admission'], 'HOLD')
        self.assertNotIn('pool-token', str(result))

    def test_existing_plan_not_relaxed(self):
        rec = json.loads((base/'recovery12.json').read_text())
        result = legacy['review'](rec)
        self.assertFalse(result['plan_errors'])
        self.assertEqual(result['admission'], 'BLOCKED')
        self.assertEqual(rec['rotfb'],r['ROTFB'])

    def test_consistent_is_not_admission(self):
        self.assertEqual(check(self.data), dict(records=4, differences=0,
                                                hardware='UNVERIFIED', admission='HOLD'))

    def test_missing_late_or_reused(self):
        for phase in self.data:
            bad = deepcopy(self.data)
            del bad[phase]
            self.reject(bad)
            for key, value in (('selection','unknown'),('bootfs','other/default'),
                               ('session',self.data['trial' if phase=='before' else 'before']['session'])):
                bad = deepcopy(self.data)
                bad[phase][key] = value
                self.reject(bad)
        self.assertIn('error', r['review'](StringIO('{"a":1,"a":2}')))

    def test_alias_or_pending_or_switch(self):
        text = self.data['before']['be']
        for val in (text.replace('NR','NRT'), text.replace('NR','N'), text+'\n'+text,
                    text.replace('000002;', '000001;'), text.replace(';/;', ';;'),
                    text.replace('000002;', '000003;'), text.replace(';;93', ';T;93')):
            bad = deepcopy(self.data)
            bad['cold']['be'] = val
            self.reject(bad)
        self.data['trial']['root'] = self.data['before']['root']
        self.reject(self.data)

    def test_scope_and_mounts(self):
        root = self.data['trial']['root']
        for point, kind, src in (('/home', 'zfs', root+'-sibling'), ('/etc','lofs','/orig'),
                                 ('/opt','nfs','remote'), ('/home','zfs',root+'/../shared'),
                                 ('/','zfs',root), ('/var','zfs',self.data['before']['root'])):
            bad = deepcopy(self.data)
            bad['trial']['mounts'].append([point,kind,src,'rw'])
            self.reject(bad)
        self.data['returned']['mounts'].pop()
        self.reject(self.data)

    def test_independent_state(self):
        for name in sorted(r['TRACK']):
            for stage in ('trial','returned','cold'):
                bad = deepcopy(self.data)
                bad[stage]['hash'][name] = 'b'*64
                self.reject(bad)
                del bad[stage]['hash'][name]
                self.reject(bad)

if __name__ == '__main__':
    unittest.main(verbosity=2)
