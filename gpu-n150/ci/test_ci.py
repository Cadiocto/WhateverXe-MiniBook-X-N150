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
import seal

GCC14 = os.environ.get('GPU_GCC14', '/usr/gcc/14/bin/gcc')


def assemble(source, output):
    sp.run([GCC14, '-m64', '-x', 'assembler', '-c', '-o', str(output), '-'],
           input=source, check=True)


class TestCI(unittest.TestCase):
    def test_transfer(self):
        with tempfile.TemporaryDirectory() as d:
            old=Path.cwd()
            try:
                os.chdir(d)
                Path('in').write_text('abc')
                self.assertEqual(seal.digest_file(Path('in')),hashlib.sha256(b'abc').hexdigest())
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
            assemble(b'.section .gpu_abi,"a"\n.quad 8,16\n',p)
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
                assemble(('.text\n'+op+'\n').encode(),p)
                self.assertEqual(len(inspect_elf.disassemble(p)),count)

    def exercise(self,raw,code,canonical=b'{"stage":"A0-R00"}'):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            e=root/'evidence'
            for name in ('seal.py','pins.json','inspect_elf.py','kfpu.py','request_input.py'):
                shutil.copy(Path(__file__).with_name(name),root)
            (root/'request.json').write_bytes(canonical)
            if raw is not None:
                e.mkdir()
                if raw=='symlink':
                    (e/'request.json').symlink_to('../request.json')
                elif raw=='directory':
                    (e/'request.json').mkdir()
                else:
                    (e/'request.json').write_bytes(raw)
            for script in ('inspect_elf.py','seal.py'):
                proc=sp.run(['python3','-B',script],cwd=d,capture_output=True,text=True)
                self.assertEqual(proc.returncode,1,proc.stderr)
                self.assertNotIn('Traceback',proc.stderr+proc.stdout)
                if script=='inspect_elf.py':
                    if code:
                        self.assertEqual(proc.stderr.strip(),'inspection FAIL '+code+' · evidence/request.json')
                        self.assertEqual(json.loads((e/'inspection-error.json').read_text()),
                            dict(result='FAIL',code=code,input='evidence/request.json'))
                    else:
                        self.assertEqual(json.loads((e/'inspection.json').read_text()),
                                         {k:{'result':'MISSING'} for k in inspect_elf.NEED})
            status=json.loads((e/'status.json').read_text())
            self.assertEqual(status['execution'],'FAIL')
            if code and code.startswith('REQUEST_'):
                self.assertEqual(status['error'],code)
            if code=='REQUEST_NOT_REGULAR':
                self.assertEqual(proc.stderr.strip(),'seal FAIL REQUEST_NOT_REGULAR · evidence unsealed')
                self.assertFalse((e/'SHA256SUMS.txt').exists())
            else:
                sp.run(['sha256sum','-c','--quiet','SHA256SUMS.txt'],cwd=e,check=True)
            self.assertFalse((root/'outputs/manifest.json').exists())

    def test_missing_and_failed_vm(self):
        self.exercise(None,'REQUEST_MISSING')
        self.exercise(b'{"stage":"A0-R00"}',None)

    def test_malformed_requests(self):
        for raw,reason in [(b'','INVALID_JSON'),(b'{','INVALID_JSON'),(b'\xff','INVALID_JSON'),
                           (b'[]','INVALID_SCHEMA'),(b'{}','INVALID_SCHEMA'),
                           (b'{"stage":null}','INVALID_SCHEMA'),(b'{"stage":1}','INVALID_SCHEMA'),
                           (b'{"stage":"garbage"}','INVALID_STAGE'),
                           (b'{"stage":"A0-R00","stage":"A0-R00"}','DUPLICATE_KEY'),
                           (b'{"stage":"R7-F03"}','MISMATCH')]:
            with self.subTest(raw=raw):
                self.exercise(raw,'REQUEST_'+reason)
        self.exercise(b'{}','REQUEST_INVALID_JSON',b'{')

    def test_nonregular(self):
        for kind in ('directory','symlink'):
            self.exercise(kind,'REQUEST_NOT_REGULAR')

    def test_nonfinite_or_invalid_scope(self):
        self.exercise(b'{"stage":"A0-R00","x":NaN}','REQUEST_INVALID_JSON')
        self.exercise(b'{"stage":"R8-S02","scope":"Z"}','REQUEST_INVALID_SCOPE')
        good=b'{"stage":"R8-S02","scope":"ABC"}'
        self.exercise(good,'MISSING_TRIALS',good)

    def test_missing_userland_components(self):
        profile=b'{"stage":"R7-F03"}'
        self.exercise(profile,'MISSING_COMPONENTS',profile)


if __name__=='__main__':
    unittest.main()
