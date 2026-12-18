import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

import chuwi_abi as m


def example(compress=False, large=False):
    names = b'\0proc\0member\0'
    width = 9000 if large else 128
    mem = struct.pack('<IHHII', 6, 1, 0, 0, 65540) if large else struct.pack('<IHH', 6, 1, 64)
    kinds = struct.pack('<IHHI', 0, 1<<11, 4, 32) + struct.pack('<IHH', 1, 6<<11|1, width) + mem
    h = struct.pack('<HBB8I', 0xcff1, 2, compress, 0, 0, 0, 0, 0, 0, len(kinds), len(names))
    return h + (zlib.compress(kinds+names) if compress else kinds+names)


class TestReader(unittest.TestCase):
    def test_ctf(self):
        for compressed in (True, False):
            for wide in (True, False):
                b = example(compressed, wide)
                self.assertEqual(m.layout(b)['proc']['bits']['member'], 65540 if wide else 64)
                with self.assertRaises((ValueError, zlib.error)):
                    m.layout(b[:-1])

    def test_reject(self):
        for b in [b'', b'plain text', b'\x7fELF\x02\x01\x01'+bytes(64)]:
            with self.assertRaises(ValueError):
                m.inspect(b)

    def test_private(self):
        def fake(args, **kw):
            self.assertTrue(args[0].startswith('/'))
            payload = {'beadm':'owner-secret;id;NR;/;2;static;1',
                       'modinfo':' 1 ffffff 01 - 0 genunix (owner-secret)',
                       'pkg':'pkg://owner-secret/system/kernel@1.2-3:4 i--',
                       'kstat':'unix:0:system_misc:boot_time 456'}
            return m.subprocess.CompletedProcess(args, 0, payload.get(Path(args[0]).name,'').encode())
        with patch.object(m.subprocess, 'run', fake), patch.object(m,'file_info',side_effect=FileNotFoundError):
            data = m.gather()
        self.assertNotIn('owner-secret',json.dumps(data))
        self.assertEqual(data['boot_time'], [456])
        self.assertEqual(data['loaded'], ['genunix'])
        self.assertEqual(data['active_be'], [m.sha(b'owner-secret')])
        self.assertEqual(data['packages'], ['system/kernel@1.2-3:4'])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'data.zip'
            m.write_report(data,out)
            with self.assertRaises(FileExistsError):
                m.write_report(data,out)
            with zipfile.ZipFile(out) as z:
                self.assertEqual(set(z.namelist()), {'REPORT.txt','abi.json','SHA256SUMS.txt'})
                self.assertIn(b'UNVERIFIED', z.read('REPORT.txt'))
                for line in z.read('SHA256SUMS.txt').decode().splitlines():
                    digest,name = line.split('  ')
                    self.assertEqual(m.sha(z.read(name)),digest)


if __name__ == '__main__':
    unittest.main()
