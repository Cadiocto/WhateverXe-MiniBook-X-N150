"""Non-native negative controls, no kernel driver execution."""
import json
import hashlib
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest
import inspect_elf
import verify
import abi_layout


class TestCI(unittest.TestCase):
    def test_transfer(self):
        with tempfile.TemporaryDirectory() as d:
            old=Path.cwd()
            try:
                os.chdir(d)
                Path('in').write_text('abc')
                Path('hash').write_bytes(sp.check_output(['sha256sum','in']))
                verify.verify('hash')
                Path('in').write_text('def')
                with self.assertRaises(ValueError):
                    verify.verify('hash')
            finally:
                os.chdir(old)

    def test_layout_reader(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'control.o'
            sp.run(['as','--64','-o',str(p)],input=b'.section .gpu_abi,"a"\n.quad 8,16\n',check=True)
            self.assertEqual(abi_layout.values(p,2),(8,16))
            match=[row for row in inspect_elf.section_inventory(p) if row['name']=='.gpu_abi']
            self.assertEqual(len(match),1)
            self.assertEqual(match[0]['size'],16)
            self.assertEqual(match[0]['sha256'],hashlib.sha256(bytes([8])+bytes(7)+bytes([16])+bytes(7)).hexdigest())
            self.assertEqual(len(set(n for n,_,_ in abi_layout.entries())),len(list(abi_layout.entries())))

    def test_rust_layout_names(self):
        checks=list(abi_layout.entries())
        self.assertEqual(len(checks),81)
        uio=[r for name,c,r in checks if name.startswith('struct uio.')]
        self.assertEqual(len(uio),10)
        self.assertTrue(all('ddi_sys::uio::uio' in expr for expr in uio))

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
