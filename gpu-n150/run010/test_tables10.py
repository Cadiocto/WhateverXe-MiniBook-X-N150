import json
from pathlib import Path
import os
import subprocess as sp
import tempfile
import unittest
import tables10 as t

GCC14 = os.environ.get('GPU_GCC14', '/usr/gcc/14/bin/gcc')


class Tables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref=json.loads((t.REFERENCE/'commands.json').read_bytes())
        src=['struct row { unsigned cmd, flags; void (*func)(void); const char *name; };']
        for name in sorted({r['handler'] for r in cls.ref}):
            src.append(('static ' if 'reject_pin' in name else '')+'void '+name+'(void) {}')
        src.append('static const struct row i915_ioctls[] __attribute__((used)) = {')
        for r in cls.ref:
            src.append('{0x%(cmd)s, %(flags)d, %(handler)s, "%(name)s"},' % r)
        with tempfile.TemporaryDirectory() as d:
            obj=Path(d)/'fixture.o'
            sp.run([GCC14,'-Werror','-Wall','-O1','-fno-pic','-fno-pie','-m64','-x','c','-c','-','-o',obj],
                   input='\n'.join(src+['};']),text=True,check=True)
            cls.raw=obj.read_bytes()

    def test_decode(self):
        r=t.decode(self.raw)
        self.assertEqual(self.ref,r['rows'])
        self.assertEqual(r['rows'][6]['cmd'],'c0106446')
        self.assertEqual(r['rows'][6]['flags'],32)

    def test_incomplete(self):
        for raw in (self.raw[:100],self.raw[:-1],bytes(18)+self.raw[18:]):
            with self.assertRaises(ValueError):
                t.decode(raw)

    def test_changed_command(self):
        cmd=bytes.fromhex('466410c020000000')
        self.assertEqual(self.raw.count(cmd),1)
        raw=self.raw.replace(cmd,bytes.fromhex('4664108020000000'))
        self.assertNotEqual(t.decode(raw)['rows'],self.ref)
        self.assertNotEqual(t.decode(raw)['table_sha256'],t.decode(self.raw)['table_sha256'])

    def test_missing_table_name(self):
        raw=self.raw.replace(b'i915_ioctls\0',b'i915_ioctXX\0')
        with self.assertRaises((ValueError,IndexError)):
            t.decode(raw)

    def test_pinned_uapi(self):
        self.assertEqual(t.overlay(t.OVERLAY),t.OVERLAY)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'linux').mkdir()
            for name in ('bits.h','const.h'):
                with self.assertRaisesRegex(ValueError,name):
                    t.overlay(root)
                (root/'linux'/name).write_bytes((t.OVERLAY/'linux'/name).read_bytes())
            self.assertEqual(t.overlay(root),root)
            (root/'linux/bits.h').write_bytes(b'')
            with self.assertRaisesRegex(ValueError,'bits.h'):
                t.overlay(root)
