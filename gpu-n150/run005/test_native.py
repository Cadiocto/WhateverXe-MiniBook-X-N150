"""Use synthetic files to test restoration, never invoke a kernel linker."""
from pathlib import Path
import tempfile
import unittest
from native import same_output_name


class LinkTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        self.original = d/'i915n/headless64/i915n'
        self.original.parent.mkdir(parents=True)
        self.original.write_bytes(b'baseline')
        self.inode = self.original.stat().st_ino
        self.copy = d/'copy'

    def tearDown(self):
        self.assertEqual(self.original.read_bytes(),b'baseline')
        self.assertEqual(self.inode,self.original.stat().st_ino)
        self.assertFalse(self.copy.with_name('original.saved').exists())

    def test_exact_name(self):
        def link():
            self.assertFalse(self.original.exists())
            self.original.write_bytes(b'experiment')
        same_output_name(self.original,self.copy,link)
        self.assertEqual(self.copy.read_bytes(),b'experiment')

    def test_restore_after_partial_link(self):
        def fail():
            self.original.write_bytes(b'partial')
            raise RuntimeError('simulated linker failure')
        with self.assertRaises(RuntimeError):
            same_output_name(self.original,self.copy,fail)
        self.assertFalse(self.copy.exists())

    def test_missing_and_invalid_output(self):
        with self.assertRaises(ValueError):
            same_output_name(self.original,self.copy,lambda:None)
        with self.assertRaises(ValueError):
            same_output_name(self.copy,self.original,lambda:None)
