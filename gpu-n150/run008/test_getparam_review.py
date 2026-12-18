import unittest
from getparam_review import model,position


class GetparamTest(unittest.TestCase):
    def test_layout(self):
        symbols=('1: 000000000000a100 1416 OBJECT LOCAL DEFAULT 7 i915_ioctls\n'
                 '2: 000000000007b610 1456 FUNC GLOBAL DEFAULT 4 i915_getparam_ioctl')
        sections='Section Header[7]:  sh_name: .rodata'
        relocs='R_AMD64_64 0xa198 0 .rela.rodata i915_getparam_ioctl'
        self.assertEqual(position(symbols,sections,relocs)['slot'],6)
        for changed in (relocs.replace('a198','a1b0'),relocs+'\n'+relocs,
                        relocs.replace(' 0 ',' 8 '),relocs.replace('rodata','data')):
            with self.assertRaises(ValueError):
                position(symbols,sections,changed)
        with self.assertRaises(ValueError):
            position(symbols,sections.replace('[7]','[8]'),relocs)

    def test_directions(self):
        one,both=0x80106446,0xc0106446
        for caller in (one,both):
            for entry in (one,both):
                row=model(caller,entry)
                self.assertEqual(row['struct_in'],16)
                self.assertEqual(row['struct_out'],16 if caller==entry==both else 0)
        for delta in (1,0x100,0x10000,0x80000000):
            with self.assertRaises(ValueError):
                model(one,one^delta)
