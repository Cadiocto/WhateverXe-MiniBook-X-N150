"""Run: python3 -B tl12_manual_failure.py /path/to/ax101-tray-143
Uses the supplied synthetic network fixtures and production Manager. No live network operations.
"""
import sys, tempfile, unittest
from pathlib import Path
root=Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(root/'tests'))
from fixtures import Sim, A

class Review(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory(); self.addCleanup(td.cleanup)
        self.s=Sim(Path(td.name))
    def failed_saved_join(self):
        s=self.s
        s.run('scan'); s.rejected=[A]; s.run('join',A)
        self.assertEqual(s.events[-1][0],'auth_timeout')
        self.assertFalse(s.p.manual())
        self.assertTrue(s.c.prefs['auto'])
        s.rejected=[]
        return s
    def test_TL12_enable_auto_after_manual_failure(self):
        s=self.failed_saved_join()
        s.run('preference','auto',False); s.run('preference','auto',True)
        for _ in range(10):
            s.tick(30); s.run()
        self.assertIsNotNone(s.s['net'], 'Explicit auto enable must not leave a silent internal block after saved-profile timeout')
    def test_control_explicit_disconnect_is_distinct(self):
        s=self.s
        s.run(); self.assertIsNotNone(s.s['net'])
        s.run('leave'); self.assertTrue(s.p.manual())
        for _ in range(10):
            s.tick(30); s.run()
        self.assertIsNone(s.s['net'])
        s.run('resume'); self.assertIsNotNone(s.s['net'])
    def test_control_resume_recovers_failed_join(self):
        s=self.failed_saved_join()
        s.run('resume'); self.assertIsNotNone(s.s['net'])

if __name__=='__main__': unittest.main(verbosity=2)
