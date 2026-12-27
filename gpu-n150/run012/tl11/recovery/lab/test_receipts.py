# SPDX-License-Identifier: MIT
"""Linux host only. Check the existing offline reader, never produce device evidence."""
from pathlib import Path
import subprocess as sp
import sys
import unittest

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'preflight'))
import test_check3_result as fixture
import check3_result as reader


class Receipts(unittest.TestCase):
    def setUp(self):
        sample=fixture.Offline()
        sample.setUp()
        self.msg,self.frames,self.words=sample.msg,sample.frames,sample.words

    def test_driver_contract(self):
        # The reader uses fixed little-endian v1 offsets. Never silently
        # reinterpret saved evidence with a newer or differently packed ABI.
        source=r'''
#include "check3_abi.h"
#include <stddef.h>
#define FIELD(member, pos, len) \
    _Static_assert(offsetof(struct n150_check3_frame, member) == pos && \
        sizeof(((struct n150_check3_frame *)0)->member) == len, #member)
_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__, "target byte order");
_Static_assert(N150_C3_VERSION == 1 && sizeof(struct n150_check3_frame) == 224, "frame");
_Static_assert(N150_C3_BEGIN == 1 && N150_C3_BIND == 2 && N150_C3_JOB == 3 &&
    N150_C3_RETIRED == 4 && N150_C3_END == 5, "phase");
_Static_assert(N150_C3_GRANT_OK == 15 && N150_C3_EXEC_OK == 240 &&
    N150_C3_STOP_OK == 15360, "status bits");
FIELD(id,16,16);
FIELD(ctx_id,32,4);
FIELD(handle,36,4);
FIELD(syncobj,40,4);
FIELD(grant,48,80);
FIELD(binding,128,32);
FIELD(job,160,24);
FIELD(engine,184,16);
FIELD(stop,200,24);
'''
        sp.run(['cc','-std=c11','-Werror','-fsyntax-only','-I',here.parents[1]/'first',
                '-x','c','-'],input=source,text=True,check=True)

    def test_reject_changed_bytes(self):
        self.assertEqual(reader.classify(self.msg,self.frames,self.words),'REVIEW_ONLY')
        for field in range(len(self.frames)):
            altered=bytearray(self.frames)
            altered[field]^=1
            self.assertEqual(reader.classify(self.msg,altered,self.words),'INCOMPLETE',field)
        for word in range(3072):
            altered=bytearray(self.words)
            altered[4*word]^=1
            self.assertEqual(reader.classify(self.msg,self.frames,altered),'INCOMPLETE',word)

    def test_reject_mixed_receipts(self):
        frames=[self.frames[i:i+224] for i in range(0,len(self.frames),224)]
        for idx in range(4):
            mixed=frames.copy()
            mixed[idx]=frames[idx+1]
            self.assertEqual(reader.classify(self.msg,b''.join(mixed),self.words),'INCOMPLETE')
            mixed[idx+1]=frames[idx]
            self.assertEqual(reader.classify(self.msg,b''.join(mixed),self.words),'INCOMPLETE')
        for summary in (fixture.CONTROL, self.msg.replace(b'00000004',b'00000005'),
                        b'Control only, EGL 1.5, llvmpipe (LLVM 17)\n'+self.msg):
            self.assertEqual(reader.classify(summary,self.frames,self.words),'INCOMPLETE')
        self.assertEqual(reader.classify(self.msg.replace(b'ns=1',b'ns=99999999'),
                                         self.frames,self.words),'REVIEW_ONLY')
        for duration in (b'0',b'100000000',b'100000001'):
            summary=self.msg.replace(b'ns=1',b'ns='+duration)
            self.assertEqual(reader.classify(summary,self.frames,self.words),'REFUSED')
        self.assertNotIn(0,reader.CODES.values())


if __name__=='__main__':
    unittest.main(verbosity=2)
