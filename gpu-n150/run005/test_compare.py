"""Synthetic inventories validate rejection paths without depending on Actions."""
import json
from pathlib import Path
import tempfile
import unittest
from compare import compare


class Review(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.iso = self.root/'isolated'
        self.iso.mkdir()
        names = ('headless','display')
        for where,sha in ((self.root,'before'),(self.iso,'after')):
            ins = {}
            for n in names:
                d = where/n
                d.mkdir()
                ins[n] = dict(result='PASS',sha256=sha,ctf_section=False,size=12,
                              imports=1,exports=1,weak=0,deps=['x'],flagged=0)
                for k,v in [('imports','foo'),('exports','bar'),('weak','')]:
                    (where/(n+'-'+k+'.txt')).write_text(v)
                (d/'resolution.tsv').write_text('foo\tx\n')
                (d/'elfdump-r.txt').write_text('  R_AMD64_PC32    0 0 .rela.text foo\n')
            (where/'inspection.json').write_text(json.dumps(ins))
        (self.iso/'links.json').write_text(json.dumps({n:dict(baseline='before',control='before',
            candidate='after',original_tu='x',control_tu='x',candidate_tu='y') for n in names}))

    def test_control(self):
        self.assertEqual(len(compare(self.root)),2)

    def test_changed_name_same_count(self):
        (self.iso/'headless-imports.txt').write_text('bar')
        with self.assertRaises(ValueError):
            compare(self.root)

    def test_provider_change(self):
        (self.iso/'display/resolution.tsv').write_text('foo\ty\n')
        with self.assertRaises(ValueError):
            compare(self.root)

    def test_link_drift(self):
        p = self.iso/'links.json'
        obj = json.loads(p.read_text())
        obj['display']['control']='changed'
        p.write_text(json.dumps(obj))
        with self.assertRaises(ValueError):
            compare(self.root)

    def test_new_relocation_class(self):
        (self.iso/'display/elfdump-r.txt').write_text('  R_AMD64_UNKNOWN   0 0 .rela.text foo\n')
        with self.assertRaises(ValueError):
            compare(self.root)

    def test_ctf_change(self):
        p = self.iso/'inspection.json'
        obj = json.loads(p.read_text())
        obj['display']['ctf_section']=True
        p.write_text(json.dumps(obj))
        with self.assertRaises(ValueError):
            compare(self.root)
