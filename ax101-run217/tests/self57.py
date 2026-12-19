"""Follow-up review, adjacent cases deliberately outside the team lead matrix."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from tl57_paths import scene,go,lost,dispatch,patch,manager,reach,priv,storage,telemetry,row,label,A,B,C,D
import unittest
class Followup(unittest.TestCase):
    def test_change_during_healthy_drain(self):
        for field in ('agent','busy','flags'):
            with self.subTest(field=field),scene() as b:
                go(b)
                steps=b.steps.copy()
                real=b.c.call
                old=b.now
                def boundary(action,**kw):
                    if action=='drain':
                        if field=='agent':b.client='other'
                        if field=='busy':b.s.update(client_busy=True)
                        if field=='flags':b.now=lambda *a:dict(old(*a),client_attached=False)
                    return real(action,**kw)
                b.c.call=boundary
                b.choose(B)
                self.assertEqual(b.steps,steps)

    def test_change_during_normal_renew(self):
        with scene() as b:
            go(b)
            steps=b.steps.copy()
            real=b.c.call
            def race(action,**kw):
                if action=='renew':b.client='other'
                return real(action,**kw)
            b.c.call=race
            b.run('renew')
            self.assertEqual(b.steps,steps)
            self.assertFalse(manager.ready(b.sample()))

    def test_route_lost_before_first_bound(self):
        with scene() as b:
            real=b.reply
            def first():
                real()
                if b.steps.count('ACK')==1:b.break_route()
            b.reply=first
            b.delay=.2
            b.run('join',C)
            self.assertFalse(manager.ready(b.sample()))
            b.settle(110)
            self.assertEqual(b.ops('wpa'),[C])
            self.assertEqual(b.steps.count('renew'),1)
            self.assertTrue(manager.ready(b.sample()))

    def test_competing_default_route(self):
        with scene() as b:
            go(b)
            b.break_route()
            real=b.now
            b.now=lambda *a:dict(real(*a),other_default=True)
            steps=b.steps.copy()
            b.settle(120)
            self.assertEqual(steps,b.steps)
            self.assertFalse(manager.ready(b.sample()))

    def test_old_ack_after_reboot(self):
        with scene() as b:
            go(b)
            old=b.s.copy()
            b.s.update(lease='INIT_REBOOT',dhcp_recv=0,gateway='',gateways=[],route=False)
            b.settle(4)
            b.s=old
            b.settle(6)
            self.assertFalse(manager.ready(b.sample()))
            b.reply()
            self.assertTrue(manager.ready(b.sample()))

    def test_lost_then_lost_foreign(self):
        with scene() as b:
            go(b)
            lost(b)
            b.client='other'
            b.sample()
            b.client='local'
            before=b.steps.copy()
            b.run()
            self.assertEqual(before,b.steps)
            self.assertFalse(manager.ready(b.sample()))

    def test_before_helper_write_error(self):
        with scene() as b:
            go(b)
            lost(b)
            old=b.steps.copy()
            with patch.object(storage,'write',side_effect=OSError(28,'fixture')):
                with self.assertRaises(OSError):b.run()
            self.assertEqual(old,b.steps)
            self.assertTrue(b.c.guard_error)

if __name__=='__main__':unittest.main(verbosity=2)
