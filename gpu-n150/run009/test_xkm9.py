import copy
import tempfile
import unittest
from pathlib import Path
import xkm9 as x
import xkm_writer9 as w


class Wire(unittest.TestCase):
    def test_reference(self):
        raw = x.fixture()
        self.assertEqual(len(raw), 2208)
        self.assertEqual(w.validate_payload(raw), x.EXPECTED)
        self.assertEqual(raw[176:180], b'AC01')
        self.assertEqual(raw[1336:1340], b'a\0\0\0')
        self.assertEqual(raw[1132], 1)
        self.assertEqual(raw[1168], 1)

    def test_u04_variants_remain_rejected(self):
        originals = {246:'0fbe22933fc45a65da6397362e3568da792eda079b7f0cc86fe055131fb90ced',
                     250:'b0322cffabd36383f58cadf8d97413a5a7a07904ea5202b8f52eb85a2fc3dfaa'}
        for pad, digest in originals.items():
            raw = x.fixture(legacy_preserve_pad=pad)
            self.assertEqual(x.sha(raw), digest)
            self.assertEqual([i for i,(l,r) in enumerate(zip(raw,x.fixture())) if l!=r],
                             [1149,1153])
            with self.assertRaises(ValueError):
                w.validate_payload(raw)

    def test_every_offset(self):
        raw = bytearray(x.fixture())
        for i in range(len(raw)):
            raw[i] ^= 1
            with self.assertRaises(ValueError, msg=str(i)):
                w.validate_payload(raw)
            raw[i] ^= 1
        for bad in (raw[:-1], raw+b'\0', b''):
            with self.assertRaises(ValueError):
                w.validate_payload(bad)

    def test_foreign_source(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            (base/'src').mkdir()
            (base/'src/xkmout.c').write_text('xkmKeyTypeDesc wire;')
            with self.assertRaises(ValueError):
                w.apply(base, None, None)


class Series(unittest.TestCase):
    def setUp(self):
        self.base = Path('/var/tmp/fixture')
        self.rows = {}
        for step, (root, stem) in w.LABELS.items():
            names = w.names(stem)
            commands = [[str(self.base/root/'bin/xkbcomp'),'-w','0','-xkm',
                         '/repo/gpu-n150/run009/map9.xkb',str(self.base/n)] for n in names]
            deps = ' libxkbfile.so.1 => '+str(self.base/root/'bin/../lib/libxkbfile.so.1')+'\n'
            row = dict(xkm=x.EXPECTED,commands=commands,xkm_series=dict(ldd=deps,
                       source=x.SOURCE_SHA,outputs=dict.fromkeys(names,x.EXPECTED)))
            log = deps+''.join('XKM '+n+' 2208 '+x.EXPECTED+'\n' for n in names)
            self.rows[step] = row, log

    def test_both_prefixes(self):
        for step, (row, log) in self.rows.items():
            self.assertEqual(w.series(step,row,log,self.base,x.fixture()),row['commands'][0][4])

    def test_wrong_library(self):
        for step, (row, log) in self.rows.items():
            for wrong in ('/usr/lib/64','/var/tmp/fixture/foreign/lib'):
                changed=copy.deepcopy(row)
                bad='libxkbfile.so.1 => '+wrong+'/libxkbfile.so.1\n'
                changed['xkm_series']['ldd']=bad
                with self.assertRaises(ValueError):
                    w.series(step,changed,bad+log,self.base,x.fixture())

    def test_incomplete_or_substituted(self):
        for step, (row, log) in self.rows.items():
            for change in ('short','source','moved','results','cmd'):
                altered=copy.deepcopy(row)
                if change=='short':
                    altered['commands'].pop()
                if change=='source':
                    altered['commands'][0][4]='/wrong/gpu-n150/run009/map9.xkb'
                if change=='moved':
                    altered['xkm']='f'*64
                if change=='results':
                    altered['xkm_series']['outputs'].popitem()
                if change=='cmd':
                    altered['commands'][0][0]='/usr/bin/xkbcomp'
                with self.assertRaises(ValueError):
                    w.series(step,altered,log,self.base,x.fixture())
            with self.assertRaises(ValueError):
                w.series(step,row,log.split('XKM')[0],self.base,x.fixture())
