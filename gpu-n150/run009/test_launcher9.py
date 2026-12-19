import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from contract import GPU
sys.path.insert(0,str(GPU/'ci'))
import launcher9


class Launcher(unittest.TestCase):
    url='https://github.com/anyvm-org/openindiana-builder/releases/download/v2.1.6/demo'

    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dest=Path(d.name)/'sample'
        self.src='def download_file(url, dest, debug=False):\n    return "fallback"\n'
        env={}
        exec(launcher9.patch(self.src),env)
        self.download=env['download_file']

    def drive(self,sequence,success):
        self.dest.write_bytes(b'old')
        def fake(cmd,timeout,**kw):
            self.assertEqual(self.dest.read_bytes(),b'old')
            self.assertEqual(timeout,70)
            self.assertEqual(cmd[-1],self.url)
            self.assertIn('--max-time',cmd)
            self.assertEqual(cmd.count('=https'),2)
            result=sequence.pop(0)
            Path(cmd[cmd.index('--output')+1]).write_bytes(b'' if result=='empty' else b'new')
            if result=='timeout':
                raise subprocess.TimeoutExpired(cmd,timeout)
            return subprocess.CompletedProcess(cmd,18 if result=='partial' else 0,
                        stdout=b'404' if result=='missing' else b'200')
        with patch('subprocess.run',side_effect=fake),patch('time.sleep'):
            self.assertIs(self.download(self.url,self.dest),success)
            self.assertFalse(sequence)
            self.assertEqual(self.dest.read_bytes(),b'new' if success else b'old')
            self.assertEqual(list(self.dest.parent.iterdir()),[self.dest])

    def test_deadline(self):
        self.drive(['timeout']*4,False)

    def test_atomic_retry(self):
        self.drive(['timeout','partial','empty','ok'],True)
        self.assertEqual(self.dest.stat().st_mode & 0o777,0o600)

    def test_missing(self):
        self.drive(['missing'],False)

    def test_guard(self):
        with self.assertRaises(RuntimeError):
            self.download(self.url+'.qcow2.zst',self.dest)
        self.assertEqual(self.download('https://example.invalid/',self.dest),'fallback')
        for src in ('',self.src*2,launcher9.patch(self.src)):
            with self.assertRaises(ValueError):
                launcher9.patch(src)
