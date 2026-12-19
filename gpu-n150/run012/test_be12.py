import json,unittest,copy
from recovery12 import review,Path


class Fallback(unittest.TestCase):
    def test_isolation(self):
        plan=json.loads(Path(__file__).with_name('recovery12.json').read_bytes())
        status=review(plan)
        self.assertEqual(status['admission'],'BLOCKED')
        self.assertFalse(status['plan_errors'])
        for key,bad in [('candidate',plan['baseline']),('default',plan['candidate']),('rollback','previous'),
                        ('xorg','21.1.25'),('selection','persistent'),('phases',plan['phases'][::-1]),
                        ('rotfb','unknown'),('real_hardware','PASS')]:
            self.assertTrue(review(dict(plan,**{key:bad}))['plan_errors'])
        for resource in ('wifi','screen','gui','network','blind input'):
            self.assertTrue(review(dict(plan,return_requires=plan['return_requires']+[resource]))['plan_errors'])
        for resource in ('shared home','EFI','SMF','backup BE','profiles'):
            self.assertTrue(review(dict(plan,trial_writes=plan['trial_writes']+[resource]))['plan_errors'])
        for key in status['missing']:
            unproved=copy.deepcopy(plan)
            unproved['evidence'][key]='PASS'
            self.assertTrue(review(unproved)['plan_errors'])
