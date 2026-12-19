"""Path diagnosis is derived from the same observation as the report."""
import tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from fixtures import A,B,C,D,row
from test_tl52 import M,N
from test_tl53 import Pending
from test_rc5 import port,empty
import priv,manager,telemetry,reach,storage

class Paths(unittest.TestCase):
    def make(self):
        h=tempfile.TemporaryDirectory()
        self.addCleanup(h.cleanup)
        gate=patch('reach.threading.Thread.start')
        gate.start()
        self.addCleanup(gate.stop)
        b=Pending(h.name)
        b.c.settings.set('auto',False)
        b.c.settings.set('external',False)
        b.c.settings.set('refresh',False)
        return b

    def test_mobile_no_ack(self):
        for mode in ('allowed','ambiguous','changed','expired','manual','revoked'):
            b=self.make()
            b.aps[:]=[row(A),row(B),dict(row(M),psk=True)]
            b.delay=9999
            b.run('join',M)
            self.assertEqual(b.s['net'],M)
            self.assertIsNone(b.c.binding)
            if mode=='ambiguous': b.p.save(N,'1'*64)
            if mode=='changed': b.p.save(C,'2'*64)
            if mode=='expired':
                b.tick(125)
                b.run('scan')
            if mode=='manual': b.p.manual(True)
            if mode=='revoked': b.c.settings.profile(C,(False,0))
            b.delay=0
            b.run('join',B)
            self.assertEqual(b.ops('wpa'),[M,B] if mode=='allowed' else [M],mode)
            self.assertNotIn(M[1],b.p.all())
            self.assertNotIn('invalidate',b.steps)

    def test_stronger_open_no_transfer(self):
        b=self.make()
        b.c.settings.set('auto',True)
        b.delay=9999
        b.run('join',B)
        self.assertNotIn('open',b.steps)
        b.s=port(None,3)
        b.ack_at=None
        b.delay=0
        disguised=[B[0],B[1],'none']
        b.aps=[row(D,'excellent'),row(disguised,'excellent'),row(C,'weak')]
        for _ in range(12):b.tick();b.run()
        self.assertEqual(b.ops('wpa'),[B,C])
        self.assertEqual(b.ops('open'),[])
        self.assertFalse(b.c.prefs['switch'])

    def test_ifconfig_flag(self):
        for rc,text,want in [(0,'iwx0: flags=1000843<UP,DHCP,IPv4> mtu 1500',True),
                             (0,'iwx0: flags=840<UP,IPv4>',False),
                             (0,'net0: flags=ffff<DHCP>',None),(1,'',None)]:
            self.assertIs(priv.running_flag(lambda *args:(rc,text)),want)
        self.assertFalse(priv.drained(dict(empty(port(B,2)),client_attached=True),B,[2,200]))
        self.assertFalse(priv.controllable(dict(port(B,2),client_attached=False)))

    def test_path_categories(self):
        for fields,expected in [(dict(present=False),'observation_failed'),(dict(port_valid=False),'radio'),
                   (dict(ip=False),'no_address'),(dict(route=False),'no_route'),
                   (dict(ack_address_match=False,ack_match=False),'wrong_address'),
                   (dict(ack_match=False),'route_ack_mismatch'),(dict(unconfirmed=True),'unconfirmed'),
                   (dict(tentative=True),'tentative'),(dict(managed=True),'managed')]:
            self.assertEqual(telemetry.path_state(dict(port(B,2),**fields),None)['local'],expected)
        for probe,expected,extra in [('internet','internet',dict(service_ok=1,web_ok=1)),
                   ('other_route','other_route',{}),('gateway_down','gateway_down',{}),
                   ('dns_down','dns_down',dict(direct_ok=0,nss_ok=0)),
                   ('partial','web_unconfirmed',dict(service_ok=2,web_ok=0)),
                   ('dns_down','nss_failed',dict(direct_ok=2,nss_ok=0)),
                   ('unknown','stale',dict(reason='stale'))]:
            d=telemetry.path_state(port(B,2),dict(probe=probe,**extra))
            self.assertEqual(d['external'],expected)
            self.assertEqual(d['epoch'],2)
            self.assertNotIn('192.0.2.',str(d))

    def test_report_links_attempt(self):
        b=self.make()
        logdir=b.home/'.local/share/ax101-217'
        logdir.mkdir(parents=True,mode=0o700)
        j=telemetry.Journal(logdir,boot=('a'*12,100))
        j('handover',state=port(B,2),op=7,phase='client_stop')
        j('handover',state=port(B,2),op=7,phase='client_stopped')
        j('renew_result',state=port(C,3),op=8,phase='renewed')
        def run(*a,**kw):return 1,''
        with patch.object(telemetry,'boot_id',return_value=('a'*12,100)),patch.object(
                telemetry,'decoded',return_value=dict(port(B,2),route=False,ack_match=False)):
            output=Path(telemetry.report(b.home,True,b.home/'unknown',run)).read_text()
        self.assertIn('PATH_STATE ',output)
        self.assertIn('"local": "no_route"',output)
        lines=[l for l in output.splitlines() if l.startswith('CURRENT_ATTEMPT ')]
        self.assertTrue(any('client_stopped' in l and '"op": 7' in l for l in lines))
        self.assertFalse(any('renewed' in l for l in lines))
        b.delay=9999
        b.run('join',B)
        receipt=b.c.pending_lease
        self.assertTrue(storage.proven(receipt,port(B,2),b.c.boot))
        with patch.object(telemetry,'boot_id',return_value=(b.c.boot,100)),patch.object(
                telemetry,'decoded',return_value=dict(port(B,2),agent_id='restarted')):
            result=Path(telemetry.report(b.home,False,b.home/'unknown',run)).read_text()
        self.assertIn('LOCAL_WIFI=unconfirmed',result)
        self.assertEqual(receipt,storage.load_guard(b.c.guard_path))
        for value in (B[0],B[1],'192.0.2.17','1'*64):self.assertNotIn(value,output)

    def test_no_routed_ack_mismatch(self):
        for addr,expect in [('192.0.2.17',True),('192.0.2.11',False)]:
            inp=iter(['712',addr,'192.0.2.9','','','712'])
            out=priv.ack_fields(dict(port(B,2),route=False,gateways=[],gateway=''),
                                lambda *a:(0,next(inp)),[])
            self.assertFalse(out['ack_match'])
            self.assertEqual(out['ack_address_match'],expect)

    def test_packet_counters_and_partial_web(self):
        b=self.make()
        b.c.settings.set('external',True)
        b.delay=9999
        b.run('join',B)
        b.delay=0
        b.run('join',C)
        self.assertTrue(manager.ready(b.events[-1][1]))
        for fault in ('nss','web','wan','vpn','ok'):
            b.access=fault
            b.tick(31)
            r=b.check()
            d=telemetry.path_state(b.c.sample(0),r)
            self.assertEqual(d['external']=='internet',fault=='ok')
            self.assertEqual(b.s['net'],C)
        self.assertEqual(b.steps.count('start'),2)
        self.assertEqual(reach.deltas({'ierrors':('iwx',20),'opackets':('iwx',200)},
                    {'ierrors':('iwx',21),'opackets':('iwx',200)}),dict(delta_ierrors=1,delta_opackets=0))

if __name__=='__main__':unittest.main(verbosity=2)
