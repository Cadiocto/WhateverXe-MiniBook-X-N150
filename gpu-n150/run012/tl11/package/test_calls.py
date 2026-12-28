# SPDX-License-Identifier: MIT
"""Compile tiny input objects only. Never load the archived driver."""
import sys
import struct
import subprocess as sp
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import calls


def driver(body,caller='i915n_private_register'):
    src = f"""
    extern int lkpi_npe_probe_owner(void);
    __attribute__((noinline)) int i915n_check3_reserve(void) {{ return 1; }}
    int {caller}(void) {{ {body} }}
    """
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'probe.o'
        sp.run(['cc','-c','-m64','-O0','-x','c','-','-o',path],text=True,input=src,check=True)
        return path.read_bytes()


class DirectCalls(unittest.TestCase):
    body='return lkpi_npe_probe_owner() && i915n_check3_reserve();'

    def test_controller(self):
        for caller in ('i915n_private_register','i915_driver_probe'):
            result=calls.analyze(driver(self.body,caller))
            calls.verify_role(result,True,True,True)
            for paired,headless,controller in ((True,False,True),(False,True,True),(True,True,False)):
                with self.assertRaises(ValueError):
                    calls.verify_role(result,paired,headless,controller)

    def test_definition_only(self):
        result=calls.analyze(driver('return 0;'))
        calls.verify_role(result,True,True,False)
        self.assertEqual(result['calls'],[])
        with self.assertRaises(ValueError):
            calls.verify_role(result,True,True,True)

    def test_not_a_registration_call(self):
        for body,caller in ((self.body,'foreign'),
                           ('return i915n_check3_reserve();','i915_driver_probe'),
                           ('return lkpi_npe_probe_owner() + (long)&i915n_check3_reserve;','i915_driver_probe'),
                           (self.body.replace('&&','&& i915n_check3_reserve() &&'),'i915_driver_probe')):
            with self.subTest(body=body,caller=caller):
                with self.assertRaises(ValueError):
                    calls.verify_role(calls.analyze(driver(body,caller)),True,True,True)

    def test_jump_not_call(self):
        raw=driver(self.body)
        sites=calls.analyze(raw)['calls']
        self.assertEqual(len(sites),2)
        sections=struct.unpack_from('<Q',raw,40)[0]
        n=struct.unpack_from('<H',raw,60)[0]
        code=[struct.unpack_from('<Q',raw,sections+i*64+24)[0] for i in range(n)
              if struct.unpack_from('<Q',raw,sections+i*64+8)[0]&4]
        self.assertEqual(len(code),1)
        changed=bytearray(raw)
        for site in sites:
            address=code[0]+int(site['offset'],16)
            self.assertEqual(changed[address],0xe8)
            changed[address]=0xe9
        self.assertEqual(calls.analyze(changed)['calls'],[])

    def test_after_link(self):
        raw=driver(self.body)
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'prefix.o'
            obj=Path(d)/'input.o'
            out=Path(d)/'linked.o'
            sp.run(['cc','-c','-m64','-x','c','-','-o',base],input=b'int marker(void){return 3;}',check=True)
            obj.write_bytes(raw)
            sp.run(['ld','-r',base,obj,'-o',out],check=True)
            both=calls.linked_calls(raw,out.read_bytes(),True,True,True)
            self.assertNotEqual(both['calls'][0]['offset'],both['module_calls'][0]['offset'])
        for bad in (driver('return 0;'),driver(self.body,'i915_driver_probe'),
                    driver(self.body.replace('&&','&& lkpi_npe_probe_owner() &&'))):
            with self.assertRaises(ValueError):
                calls.linked_calls(raw,bad,True,True,True)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            calls.analyze(driver(self.body)[:65])


if __name__=='__main__':
    unittest.main()
