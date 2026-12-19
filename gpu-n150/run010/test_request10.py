import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest
HERE=Path(__file__).resolve().parent
CI=HERE.parent/'ci'
sys.path.insert(0,str(CI))
import request_input as r


class Profile(unittest.TestCase):
    def test_kernel(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'request.json'
            with self.assertRaisesRegex(r.RequestError,'MISSING'):
                r.read_request(f)
            ref=dict(stage='R10-K01',scope='TABLES',reason='read both tables')
            f.write_text(json.dumps(ref))
            self.assertEqual(r.read_request(f),ref)
            ref['stage']='R10-K02'
            f.write_text(json.dumps(ref))
            self.assertEqual(r.read_request(f),ref)
            for change in (dict(stage='R10-K00'),dict(stage='R10-K99'),dict(reason=''),
                           dict(scope='UNIFIED'),dict(extra=True),dict(stage='R9-U05')):
                f.write_text(json.dumps({**ref,**change}))
                with self.assertRaises(r.RequestError):
                    r.read_request(f)

    def test_scripts(self):
        for name in ('hosted.sh','guest.sh'):
            sp.run(['bash','-n',CI/name],check=True)
        for name in ('inspect_elf','request_input','seal','prepare'):
            compile((CI/(name+'.py')).read_text(), name, 'exec')
