# SPDX-License-Identifier: MIT
"""Compile tiny offline call-site controls. Never link to the kernel."""
import sys
import subprocess as sp
from pathlib import Path
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualify as q


def object_code(caller, names):
    text = 'void vgatext_npe_transfer(void) {}\n'
    text += ''.join('extern void '+n+'(void);\n' for n in sorted(set(names)))
    text += 'void '+caller+'(void) { ' + ' '.join(n+'();' for n in names) + ' }'
    with tempfile.TemporaryDirectory() as td:
        obj = Path(td)/'control.o'
        sp.run(['cc','-m64','-O0','-c','-x','c','-','-o',obj], input=text.encode(), check=True)
        return obj.read_bytes()


class Check(unittest.TestCase):
    def test_owner(self):
        names = sorted(q.SERVICE)+[q.TRANSFER, 'lkpi_npe_receipt_v1']
        q.service(object_code(q.OWNER,names),True)
        for i in range(len(names)):
            with self.assertRaises(ValueError):
                q.service(object_code(q.OWNER,names[:i]+names[i+1:]),True)
        with self.assertRaises(ValueError):
            q.service(object_code('other',names),True)
        with self.assertRaises(ValueError):
            q.service(object_code(q.OWNER,names),False)

    def test_remove(self):
        good = object_code('i915_driver_remove',[q.SNAP])
        q.snapshot(good,True)
        with self.assertRaises(ValueError):
            q.snapshot(good,False)
        for caller, names in [('other',[q.SNAP]), ('i915_driver_remove',[]),
                              ('i915_driver_remove',[q.SNAP,q.SNAP])]:
            with self.assertRaises(ValueError):
                q.snapshot(object_code(caller,names),True)


if __name__ == '__main__':
    unittest.main()
