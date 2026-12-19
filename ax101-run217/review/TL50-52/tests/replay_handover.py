"""Team Lead RC5. Synthetic network, real packaged state machine. See 02-REPLAY-RU.md."""
import argparse, sys, tempfile, unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
args=argparse.ArgumentParser()
args.add_argument('source',type=Path,help='directory containing tests/ and app/')
args.add_argument('--app',type=Path,help='optional unpacked Installer app/')
opt=args.parse_args()
root=opt.source.resolve()
app=opt.app.resolve() if opt.app else root/'app'
sys.path[:0]=[str(app),str(root/'tests')]
import manager, priv, controller, reach, storage, axio
from test_rc5 import Bench, A, B, C, D, port, row
for mod in (manager,priv,controller,reach,storage,axio):
    assert Path(mod.__file__).resolve().parent==app,mod
print('under_test',axio.V,flush=True)
@contextmanager
def setup(auto=True):
    with tempfile.TemporaryDirectory() as h, patch('reach.threading.Thread.start'):
        b=Bench(h)
        b.c.prefs.update(auto=auto,switch=False,external=True,refresh=False)
        b.c.last_good=A
        try:
            yield b
        finally:
            b.c.close()

def poll(b,seconds=180):
    # One poll per second. New address obtained only by an explicit client start in this model.
    for _ in range(seconds):
        b.tick(1)
        b.run()
        if b.s.get('ip') and b.s.get('ack_match'):
            break

def show(b,case):
    print(case,'switch',b.c.prefs['switch'],'auto',b.c.prefs['auto'],
          'time',round(b.t,2),'steps',b.steps,'source',b.s['net']==A,'port',b.s.get('port_valid'),
          'ip',b.s['ip'],'pause',b.c.join_pause,'blocked',b.c.blocked,
          'ready',manager.ready(b.c.sample(b.c.seq)),flush=True)

class Handover(unittest.TestCase):
    def expect_restored(self,b):
        self.assertFalse(b.ops('radio_off') or b.ops('radio_on') or b.ops('open'))
        self.assertFalse(b.c.prefs['switch'])
        self.assertEqual(b.s['net'],A)
        self.assertTrue(manager.ready(b.c.sample(b.c.seq)), 'confirmed source RUN left without working DHCP')
        self.assertLessEqual(b.steps.count('start'),1)
        self.assertFalse(b.c.blocked)
        self.assertNotEqual(b.c.watch.status,'internet','unverified success')
    def guarded(self,field,value,new=False):
        with setup() as b:
            initial=priv.generation(b.s)
            call=b.c.call
            replies=[]
            def real(name,**kw):
                result=call(name,**kw)
                if name=='drain' and not result['rc']:
                    # The unrelated route / resolver observation changes after the old
                    # address has gone. This is the ONLY event injected here.
                    b.s[field]=value
                if name=='wpa':
                    replies.append((result.get('stage'),result['rc']))
                return result
            b.c.call=real
            b.run('join',B,*(['synthetic-input',False] if new else []))
            event=b.events[-1][0]
            print('context',field,'new',new,'WPA reply',replies,'event',event,flush=True)
            self.assertNotIn('wpa',b.steps,'stale authorization used')
            self.assertNotIn(event,('ready','unsaved'))
            poll(b)
            show(b,field)
            self.assertEqual(priv.generation(b.s),initial)
            self.expect_restored(b)
    def test_TL50_route_after_drop(self):
        self.guarded('route_id','unrelated-route-updated')
    def test_TL50_resolver_after_drop(self):
        self.guarded('resolver_id','new-resolver-config')
    def test_TL50_new_target_after_drop(self):
        self.guarded('route_id','unrelated-route-updated',True)
    def test_TL50_driver_busy_after_drop(self):
        with setup() as b:
            def injected(name,**kw):
                if name!='wpa':
                    return b.call(name,**kw)
                with patch.object(priv,'snapshot',b.now):
                    return priv.perform(name,kw,b.run_os,lambda key,val:16)
            b.c.call=injected
            b.run('join',C)
            poll(b)
            show(b,'property busy')
            self.expect_restored(b)
    def test_TL50_target_expires_auto_disabled(self):
        with setup(False) as b:
            b.tick(44.9)
            def injected(name,**kw):
                out=b.call(name,**kw)
                if name=='drain':
                    b.tick(.3)
                return out
            b.c.call=injected
            b.run('join',B)
            poll(b)
            show(b,'scan expired')
            self.assertNotIn('wpa',b.steps,'stale target')
            self.assertFalse(b.c.prefs['auto'])
            self.expect_restored(b)
    def test_control_healthy_switch_all_directions(self):
        with setup() as b:
            for n in (C,B,A,B,C,A)*10:
                b.c.scan_time=b.t
                b.run('join',n)
                self.assertEqual(b.s['net'],n)
                self.assertTrue(manager.ready(b.c.sample(b.c.seq)))
                self.assertEqual(b.check()['probe'],'internet')
            self.assertEqual(b.steps.count('ACK'),60)
            self.assertFalse(set(b.steps)&{'radio_off','radio_on','renew','open','invalidate'})
    def test_control_no_automatic_open(self):
        with setup() as b:
            b.s=port(None,2)
            b.aps[:]=[row(D,'excellent')]
            b.c.aps=b.aps
            for _ in range(60):
                b.tick(5)
                b.run()
            self.assertTrue(b.ops('scan'))
            self.assertFalse(b.ops('open'))
    def test_control_off_after_failed_transition(self):
        with setup() as b:
            def guard(name,**kw):
                r=b.call(name,**kw)
                if name=='drain':
                    b.s['route_id']='changed'
                return r
            b.c.call=guard
            b.run('join',C)
            b.run('power_off')
            cut=len(b.steps)
            poll(b,30)
            self.assertFalse(b.c.prefs['enabled'])
            self.assertFalse(set(b.steps[cut:])&{'radio_on','start','wpa','open','renew','invalidate'})
    def test_control_no_roam_on_wan(self):
        with setup() as b:
            b.access='wan'
            for _ in range(9):
                b.check()
                b.tick(31)
            self.assertEqual(b.s['net'],A)
            self.assertFalse(b.steps)
            self.assertFalse(b.c.prefs['switch'])

    def mobile(self,rotate,deny=None):
        with setup() as b:
            current=[C[0],'02:09:00:00:00:01' if rotate else C[1],'wpa']
            b.aps[:]=[row(A),dict(row(current),psk=True)]
            self.assertEqual(b.p.owners(b.c.aps,b.p.all()).get(tuple(current)),C)
            b.run('join',current)
            self.assertTrue(manager.ready(b.c.sample(b.c.seq)))
            self.assertEqual(b.s['net'],current)
            self.assertTrue(b.s['ack_match'] and b.s['port_valid'])
            b.access='arp'
            result=[b.check()['probe']]
            self.assertEqual(result,['gateway_down'])
            if deny=='revoke':
                b.c.settings.profile(C,(False,0))
            if deny=='forget':
                b.p.forget(C)
            if deny=='new_run':
                b.s=port(current,b.s['epoch']+1)
            for i in range(3 if deny!='new_run' else 1):
                b.tick(4)
                result.append(b.check()['probe'])
            print('mobile rotated',rotate,'deny',deny,'probes',result,'actions',b.steps,flush=True)
            self.assertFalse(b.ops('radio_off') or b.ops('radio_on') or b.ops('open') or b.ops('renew'))
            self.assertFalse(b.c.prefs['switch'])
            self.assertEqual(b.s['net'],current)
            if deny:
                self.assertNotIn('invalidate',b.steps)
            else:
                self.assertEqual(b.steps.count('invalidate'),1, 'eligible authorized connection not repaired')
                self.assertEqual(result[-1],'internet')
    def test_control_mobile_exact(self):
        self.mobile(False)
    def test_TL52_mobile_rotated(self):
        self.mobile(True)
    def test_control_mobile_revoked(self):
        self.mobile(True,'revoke')
    def test_control_mobile_forgotten(self):
        self.mobile(True,'forget')
    def test_control_mobile_replaced(self):
        self.mobile(True,'new_run')

if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
