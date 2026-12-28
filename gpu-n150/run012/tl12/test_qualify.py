# SPDX-License-Identifier: MIT
"""Compile tiny offline call-site controls. Never link to the kernel."""
import sys
import subprocess as sp
from pathlib import Path
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualify as q


def object_code(caller, names, controls=()):
    text = 'void vgatext_npe_transfer(void) {}\n'
    text += ''.join('extern void '+n+'(void);\n' for n in sorted(set(names)))
    text += 'void '+caller+'(void) { ' + ' '.join(n+'();' for n in names) + ' }'
    for label, fn in controls:
        text += '\nvoid '+label+'(void) { ' + fn + '(); }'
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

    def test_watched(self):
        names = sorted(q.SERVICE)+[q.TRANSFER, 'lkpi_npe_receipt_v1']
        a, b = [(f,'lkpi_npe_receipt_v1') for f in ('vgt_expire','vgt_live')]
        q.service(object_code(q.OWNER,names,[a,b]), True, watched=True)
        for controls in ([], [a], [b], [a,('other',b[1])],
                         [a,(b[0],'lkpi_npe_shutdown')]):
            with self.assertRaises(ValueError):
                q.service(object_code(q.OWNER,names,controls), True, watched=True)
        with self.assertRaises(ValueError):
            q.service(object_code(q.OWNER,names,[a,b]),True,watched=False)
        with self.assertRaises(ValueError):
            q.service(object_code(q.OWNER,names[:-1],[a,b]),True,watched=True)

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
