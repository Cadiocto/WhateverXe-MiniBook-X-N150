"""No access to a real boot environment. All system data come from fixtures."""
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe as p

BASE = ['Id Loadaddr Size Info Rev Module Name',
        '0 ffffffff80000000 42887 - 0 unix (SunOS)',
        '1 ffffffff80200000 73637 - 0 genunix (Generic)',
        '122 fffffffff000ba50 801c 85 1 vgatext (text)']
ROOT = 'myprivatepool/ROOT/HipsterA'


class Probe(unittest.TestCase):
    def setUp(self):
        self.lines = []
        self.table = BASE.copy()
        self.boot = [ROOT]
        self.be = ['HipsterA;guid;NR;/;123;static;555']
        self.zone = ['global']
        self.hint = []
        self.u = types.SimpleNamespace(sysname='SunOS', machine='i86pc', version='c893')
        self.patches = [
            patch.object(p.os, 'uname', return_value=self.u),
            patch.object(p.os, 'getuid', return_value=101),
            patch.object(p.os, 'geteuid', return_value=101),
            patch.object(p.c, 'run', side_effect=self.run_cmd),
            patch.object(p.c, 'say', side_effect=self.lines.append),
            patch.object(p.c, 'digest', return_value=p.ROTFB12),
            patch.object(p.c, 'loader', return_value=('fixture','efi')),
            patch.object(p.c, 'read_mounts', return_value=[ROOT+' / zfs rw 0'])]
        for m in self.patches:
            m.start()
            self.addCleanup(m.stop)

    def run_cmd(self, args):
        return {('/usr/bin/zonename',):self.zone,
                ('/usr/sbin/zpool','get','-H','-o','value','bootfs','myprivatepool'):self.boot,
                ('/usr/sbin/beadm','list','-H'):self.be,
                ('/usr/sbin/modinfo',):self.table,
                ('/sbin/devprop','-s','efi-systype'):['64'],
                ('/sbin/devprop','-s','zfs-bootonce'):self.hint}[tuple(args)]

    def test_baseline(self):
        self.assertEqual(p.main(), 0)
        s = '\n'.join(self.lines)
        self.assertIn('i915n отсутствует', s)
        self.assertIn('Метка для сравнения', s)
        self.assertIn('HOLD', s)
        self.assertNotIn('HipsterA', s)
        self.assertNotIn('myprivatepool', s)
        self.assertEqual(p.c.run.call_count, 11)

    def test_loaded(self):
        self.table.append('103 ffffffff 31ae 11 1 i915n (GPU)')
        self.assertEqual(p.main(), 3)
        self.assertIn('i915n загружен', '\n'.join(self.lines))

    def test_unavailable(self):
        for rows in [[], BASE[3:], BASE + ['bogus'], BASE + ['3 0 0 - 0']]:
            self.assertIsNone(p.modules(rows))
        self.table = []
        self.assertEqual(p.main(), 3)
        self.assertIn('нет надёжных данных', '\n'.join(self.lines))

    def test_compare(self):
        self.assertEqual(p.main(), 0)
        tag = [line.split()[-1] for line in self.lines if 'Метка для' in line][0]
        self.assertEqual(len(tag), 24)
        self.assertEqual(p.main(tag), 0)
        self.assertIn('Метка совпала', str(self.lines))
        self.u.version = 'other'
        self.assertEqual(p.main(tag), 3)
        self.assertIn('Метка изменилась', str(self.lines))

    def test_drift(self):
        one = p.snapshot()
        self.table.pop()
        self.assertEqual(p.report(one, p.snapshot()), 3)
        self.assertNotIn('Метка для сравнения', '\n'.join(self.lines))

    def test_bootfs(self):
        self.boot = [ROOT+'B']
        self.assertEqual(p.main(), 3)

    def test_temporary(self):
        self.be = ['HipsterA;guid;NRT;/;123;static;555']
        self.assertEqual(p.main(), 3)

    def test_pending(self):
        self.hint = ['unknown']
        self.assertEqual(p.main(), 3)

    def test_digest(self):
        p.c.digest.return_value = None
        self.assertEqual(p.main(), 3)

    def test_zone(self):
        self.zone = ['other']
        self.assertEqual(p.main(), 2)
        p.c.read_mounts.assert_not_called()

    def test_root(self):
        p.os.geteuid.return_value = 0
        self.assertEqual(p.main(), 2)
        p.c.run.assert_not_called()

    def test_platform(self):
        self.u.sysname = 'Linux'
        self.assertEqual(p.main(), 2)
        p.c.run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
