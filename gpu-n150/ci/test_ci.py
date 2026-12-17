"""Non-native negative controls, no kernel driver execution."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest
import inspect_elf


class TestCI(unittest.TestCase):
    def test_instruction_control(self):
        with tempfile.TemporaryDirectory() as d:
            for op, count in [('nop',0),('movaps %xmm0,%xmm1',1),('fldz',1),('vzeroupper',1)]:
                p=Path(d)/'control.o'
                sp.run(['as','--64','-o',str(p)],input=('.text\n'+op+'\n').encode(),check=True)
                self.assertEqual(len(inspect_elf.disassemble(p)),count)

    def test_missing_and_failed_vm(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for p in ('seal.py','pins.json'):
                shutil.copy(Path(__file__).with_name(p),root)
            (root/'request.json').write_text('{"stage":"A0-R00"}')
            self.assertEqual(sp.run(['python3',str(Path(__file__).with_name('inspect_elf.py').resolve())],cwd=d).returncode,1)
            self.assertEqual(sp.run(['python3','seal.py'],cwd=d).returncode,1)
            self.assertEqual(json.loads((root/'evidence/status.json').read_text())['execution'],'FAIL')
            sp.run(['sha256sum','-c','SHA256SUMS.txt'],cwd=root/'evidence',check=True)
            self.assertFalse((root/'outputs/manifest.json').exists())


if __name__=='__main__':
    unittest.main()
