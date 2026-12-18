import unittest
import zlib
from chuwi_abi import sha,layout
from ctf_padding import padded
from test_collector import example


class Padding(unittest.TestCase):
    def test_allowed(self):
        for n in (1,108394):
            b=example(True)
            v=b+bytes(n)
            with self.assertRaises(ValueError):
                layout(v)
            self.assertEqual(padded(v,sha(v),n),layout(b))

    def test_unauthorized(self):
        b=example(True)+bytes(13)
        for h,n in ((sha(b),0),(sha(b),12),(sha(b),14),('0'*64,13)):
            with self.assertRaises(ValueError):
                padded(b,h,n)

    def test_tampered(self):
        b=example(True)
        for bad in (b+b'\x01',b+zlib.compress(b'junk'),b[:-4]+bytes(4),example(False)+bytes(4)):
            with self.assertRaises((ValueError,zlib.error)):
                padded(bad,sha(bad),len(bad)-len(b) if len(bad)>len(b) else 4)


if __name__=='__main__':
    unittest.main()
