"""Negative controls for replay of the five selected unix CTF layouts."""
import json
from pathlib import Path
import unittest

from verify_run import check_unix_layout


class Replay(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / 'evidence/run004'
        self.layout = json.loads((root / 'padded-unix.json').read_text())['layout']
        self.baseline = json.loads((root / 'baseline.json').read_text())['layout']
        self.reference = {name: {**v['bits'], '#size': v['bytes']}
                          for name, v in self.layout.items()}

    def check(self):
        check_unix_layout(self.layout, self.reference, self.baseline)

    def test_exact(self):
        self.check()

    def test_wrong_offset_same_count(self):
        bits = self.layout['proc']['bits']
        bits[next(iter(bits))] += 8
        with self.assertRaisesRegex(ValueError, 'unix vs A1'):
            self.check()

    def test_wrong_native_size(self):
        self.reference['dev_ops']['#size'] += 8
        with self.assertRaisesRegex(ValueError, 'unix vs ctfdump'):
            self.check()

    def test_substituted_type(self):
        self.reference['other'] = self.reference.pop('cb_ops')
        with self.assertRaisesRegex(ValueError, 'unix type set'):
            self.check()


if __name__ == '__main__':
    unittest.main()
