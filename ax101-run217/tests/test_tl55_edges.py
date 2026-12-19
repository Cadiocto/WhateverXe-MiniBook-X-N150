"""No previous connected source, interrupted controller and unsolicited ACK."""
import tempfile,unittest
from unittest.mock import patch
from test_tl53 import Pending
from test_rc5 import A,B,C,port,empty,manager,row

class Edges(unittest.TestCase):
    def make(self):
        h=tempfile.TemporaryDirectory()
        self.addCleanup(h.cleanup)
        gate=patch('reach.threading.Thread.start')
        gate.start()
        self.addCleanup(gate.stop)
        b=Pending(h.name)
        self.addCleanup(lambda:b.c.close())
        b.c.boot='d'*12
        b.c.record(0,b.s,True,True)
        b.c.settings.set('auto',True)
        b.c.settings.set('external',False)
        b.c.settings.set('refresh',True)
        b.delay=9999
        return b

    def cold(self):
        b=self.make()
        b.s=port(None,1)
        b.c.last_radio=None
        b.aps[:]=[row(B)]
        b.c.scan_due=0
        return b

    def test_auto_first_timeout_manual_next(self):
        for restart in (False,True):
            b=self.cold()
            b.run()
            self.assertEqual(b.steps,['wpa','cache','start'])
            if restart:
                b.c.close()
                b.new()
                b.c.boot='d'*12
            b.aps[:]=[row(B),row(C)]
            b.tick(185)
            b.run('scan')
            b.delay=0
            b.run('join',C)
            self.assertEqual(b.steps,['wpa','cache','start','drop','wpa','cache','start','ACK'])
            self.assertTrue(manager.ready(b.events[-1][1]))
            self.assertFalse(b.ops('renew') or b.c.prefs['switch'])

    def test_cold_foreign_before_start(self):
        for when in ('before_guard','before_helper'):
            b=self.cold()
            def call(name,**kw):
                if when=='before_helper' and name=='fresh':
                    b.s=port(B,2)
                r=b.call(name,**kw)
                if when=='before_guard' and name=='wpa':
                    b.s=port(B,2)
                return r
            b.c.call=call
            b.run()
            for _ in range(5):b.tick(121);b.run()
            self.assertEqual(b.steps,['wpa'],when)
            self.assertFalse(manager.ready(b.c.sample(0)))

    def test_no_idle_drop_after_guard_loss(self):
        b=self.make()
        b.run('join',B)
        old=b.steps.copy()
        b.c.close()
        b.c.guard_path.unlink()
        b.new()
        b.c.boot='d'*12
        for _ in range(6):b.tick(121);b.run()
        self.assertEqual(b.steps,old)
        self.assertTrue(b.ops('scan'))
        self.assertFalse(manager.ready(b.c.sample(0)))

    def test_idle_without_owner_or_on_unknown_port(self):
        for state in ('SELECTING','BOUND','REQUESTING','PRE_BOUND','INIT_REBOOT'):
            b=self.make()
            b.s=port(B,2) if state=='BOUND' else empty(port(B,2))
            b.s.update(lease=state,rcs={'dhcp':0},dhcp_sent=1,dhcp_recv=0,dhcp_bad=0)
            for _ in range(6):b.tick(121);b.run()
            self.assertEqual(b.steps,[],state)
            self.assertFalse(manager.ready(b.c.sample(0)))

    def test_no_success_for_refused_renew_with_unsolicited_ack(self):
        for rc in (16,124,125):
            b=self.make()
            def rejected(name,**kw):
                if name=='renew':
                    b.s['ack_id']='unrelated'
                    return dict(rc=rc,stage='guard')
                return b.call(name,**kw)
            b.c.call=rejected
            b.run('renew')
            self.assertEqual(b.events[-1][0],'renew_failed')
            self.assertTrue(manager.ready(b.events[-1][1]))
            self.assertFalse(b.steps)
            result=[v for k,v in b.logs if k=='renew_result']
            self.assertEqual([(v['rc'],v['phase']) for v in result],[(rc,'renew_failed')])

        # Contrast a timeout *after* submission on the same proven lease.
        for change,want in (({},'renewed'),({'epoch':7},'lost'),({'route':False},'renew_failed')):
            b=self.make()
            def dispatched(name,**kw):
                if name=='renew':
                    b.s.update(ack_id='fresh',**change)
                    return dict(rc=124,stage='ipadm')
                return b.call(name,**kw)
            b.c.call=dispatched
            b.run('renew')
            self.assertEqual(b.events[-1][0],want)

if __name__=='__main__':unittest.main(verbosity=2)
