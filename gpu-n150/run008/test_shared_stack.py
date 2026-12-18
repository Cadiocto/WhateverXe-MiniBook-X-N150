import unittest
from shared_stack import paths


class SharedStackTest(unittest.TestCase):
    def test_components(self):
        row='[0] NEEDED 0xa libc.so.1\n[1] SONAME 0xb libva.so.2\n[2] RUNPATH 0xc /lib:/usr/lib\n'
        obj={'libva.so.2':dict(needed=['libc.so.1'])}
        self.assertEqual(paths(row,obj),{'libva.so.2':['/lib','/usr/lib']})
        for changed in (row+row,row.replace('libc.so.1','libc.so.2'),row.replace(':/','::/'),
                        row.replace('libva','other'),row.replace('RUNPATH','RPATH')):
            with self.assertRaises(ValueError):
                paths(changed,obj)
