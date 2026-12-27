# SPDX-License-Identifier: MIT
"""Synthetic in-memory unit tests. No result or hardware files are generated."""
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check3_result as mod

CONTROL = (b'TL11 id=redacted rc=13 elapsed_ns=188510156 mismatch=0 exact=1 '
           b'executor=0 stop=0 cleanup=0\n')


class Offline(unittest.TestCase):
    def setUp(self):
        ids = (1, 2, 3, 4)
        self.msg = (b'TL11 id=00000001000000020000000300000004 rc=14 elapsed_ns=1 '
                    b'mismatch=0 exact=1 executor=1 stop=1 cleanup=0\n')
        rows = [struct.pack('<6Q8I', 9, 7, 8, 6, 4, 5, 0, 16, 0x8086, 0x46d4, 0x1e50, 0x8039, 0, 15),
                struct.pack('<2Q4I', 10, 11, 12288, 4096, 4096, 0),
                struct.pack('<3Q', 1, 2, 3), struct.pack('<4I', 0, 0, 1, 240),
                struct.pack('<2Q2I', 7, 7, 15360, 0)]
        self.frames = b''.join((struct.pack('<12I', 1, 224, i, 0, *ids, 7, 8 if i>1 else 0,
                                            9 if i>2 else 0, 0) + b''.join(rows[:i])).ljust(224,b'\0')
                               for i in range(1,6))
        self.words = struct.pack('<3072I', *[((ids[j%4] ^ 0xc93f7801 ^ (j * 0x3c6ef35f)) ^
                          (0x9e3779b9 if j==1535 else 0)) & 0xffffffff for j in range(3072)])

    def test_control(self):
        self.assertEqual(mod.classify(CONTROL), 'CONTROL_ONLY')
        self.assertEqual(mod.classify(b'Control only, EGL 1.5, llvmpipe (LLVM 17)\n'+CONTROL), 'CONTROL_ONLY')
        self.assertEqual(mod.classify(CONTROL.replace(b'rc=13', b'rc=11')), 'REFUSED')

    def test_incomplete(self):
        for row in (b'', self.msg, self.msg*2, self.msg+b'X', CONTROL+self.msg, CONTROL*2):
            self.assertEqual(mod.classify(row), 'INCOMPLETE')
        self.assertEqual(mod.classify(self.msg, self.frames, self.words[:-1]), 'INCOMPLETE')
        self.assertEqual(mod.classify(self.msg, self.frames[:-1], self.words), 'INCOMPLETE')

    def test_refusals(self):
        for old,new in ((b'ns=1', b'ns=100000000'),(b'cleanup=0', b'cleanup=1'),
                        (b'stop=1',b'stop=0'), (b'executor=1',b'executor=0'),
                        (b'exact=1',b'exact=0'),(b'mismatch=0',b'mismatch=1')):
            self.assertEqual(mod.classify(self.msg.replace(old,new),self.frames,self.words), 'REFUSED')

    def test_review_only(self):
        self.assertEqual(mod.classify(self.msg,self.frames,self.words),'REVIEW_ONLY')
        self.assertNotIn(0, mod.CODES.values())
        for pos in (0,1,2,1535,3071):
            words=bytearray(self.words)
            words[4*pos]^=1
            self.assertEqual(mod.classify(self.msg,self.frames,words),'INCOMPLETE')
        for pos in (0,8,16,32,79,128,200,224+145,448+175,672+190,896+196,1119):
            frames=bytearray(self.frames)
            frames[pos]^=1
            self.assertEqual(mod.classify(self.msg,frames,self.words),'INCOMPLETE')


if __name__ == '__main__':
    unittest.main()
