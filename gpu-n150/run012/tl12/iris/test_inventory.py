#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
from pathlib import Path
from struct import pack
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory import HEADER, OBJ, decode


class Inventory(unittest.TestCase):
    def make(self, hdr=None, target=None, sizes=(65536, 12288)):
        a = [2,0,2,0,768,0,0,1,0,0xc1801,1,0,3,2]
        b = [2,0,0,0,0x20000,0x5c,0,0]
        if hdr:
            a[hdr[0]] = hdr[1]
        if target:
            b[target[0]] = target[1]
        return (HEADER.pack(*a) + OBJ.pack(1,0,0,0,0x10000,0x18,0,0) +
                OBJ.pack(*b) + pack('<II', *sizes))

    def test_exact(self):
        self.assertEqual((HEADER.size, OBJ.size), (76,56))
        d = decode(self.make())
        self.assertEqual(d['pages'], 19)
        self.assertEqual([o['role'] for o in d['objects']], ['batch','target'])
        self.assertEqual(decode(self.make(target=(4,0xffff800000001000)))['pages'],19)

    def test_negative(self):
        good = self.make()
        for bad in [good + b'x'] + [good[:i] for i in range(len(good))]:
            self.assertRaises(ValueError, decode, bad)
        for k, v in enumerate([8,1,17,8,65537,1,1,2,1,0,0,1,0,1]):
            self.assertRaises(ValueError, decode, self.make(hdr=(k,v)))
        for k, v in [(0,1),(1,1),(2,1),(3,3),(4,0x1f000),(4,0x20001),
                     (4,0x900000000000),(4,0xfffffffffffff000),
                     (5,0x58),(5,0x1c),(5,0x5d),(6,2),(7,1)]:
            self.assertRaises(ValueError, decode, self.make(target=(k,v)))
        for size in [0,4096,12289]:
            self.assertRaises(ValueError, decode, self.make(sizes=(65536,size)))


if __name__ == '__main__':
    unittest.main()
