from pathlib import Path
import unittest
import handoff11 as h


class Observation(unittest.TestCase):
    def test_key_and_panel_mutations(self):
        for i in [1,2]:
            text=(Path(__file__).resolve().parents[1]/('evidence/run011/P08-%d.log'%i)).read_text()
            h.controls(text)
            for original,replacement in [('symbol=Cyrillic_EF','symbol=A'),('0x2 group=0','0x1 group=0'),
                                         ('locked=1','locked=0'),(' mate-panel\n',' other\n')]:
                self.assertIn(original,text)
                with self.assertRaises(ValueError):h.controls(text.replace(original,replacement,1))
            for extra in ('\n 123         55 mate-panel\n','\nKEY fake','\nUnable to load ui file'):
                with self.assertRaises(ValueError):h.controls(text+extra)
