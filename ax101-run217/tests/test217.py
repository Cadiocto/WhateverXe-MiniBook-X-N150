"""Public deterministic fixtures; no packet leaves the stand."""
import os,sys,unittest,random,json,time,tempfile,struct,threading,socket
from unittest.mock import patch,Mock
from fixtures import *
import reach,survey,priv

def metadata(seq=7,phase=2,count=1,age=1300):
    return '1-%d-%d-%d-0-0-%d-1'%(seq,phase,count,age)
def entry(seq=7,ch=36,mhz=5180,sec=1,ssid='Lab'):
    return '%d-%d-%d-69-%d-020000000001%s'%(seq,ch,mhz,sec,ssid.encode().hex())

class Survey(unittest.TestCase):
    def play(self,rows):
        calls=[]
        data=iter(rows)
        def get(name):
            self.assertTrue(name.startswith('_ax217_'))
            return next(data)
        return survey.scan(lambda *a:calls.append(a) or 0,get,pause=lambda dt:None),calls
    def test_complete(self):
        r,calls=self.play([metadata(6),metadata(7,1),metadata(),entry(),metadata()])
        self.assertEqual((r['source'],r['seq'],len(calls)),('umac',7,1))
        self.assertEqual(r['aps'][0]['freq'],5180)
        self.assertEqual(r['aps'][0]['net'][-1],'wpa')
        self.assertEqual(calls,[(b'_ax217_action',b'v1-start')])
    def test_reuse(self):
        r,calls=self.play([metadata(7,1),metadata(),entry(),metadata()])
        self.assertEqual((r['rc'],calls),(0,[]))
    def test_admission(self):
        for val in ('','0-0-0-0-0-0-0-0',metadata(count=60),metadata(2**32),'1-9-1-0-0-1-0-0'):
            r,calls=self.play([val])
            self.assertTrue(r['rc'] and not calls)
    def test_error(self):
        for a in [[metadata(6),metadata(7,3)],[metadata(6),metadata(),entry(),metadata(8)],
                  [metadata(6),metadata(),entry(8)],[metadata(7,4),metadata(7,4)]]:
            r,_=self.play(a)
            self.assertTrue(r['rc'] and not r['aps'])
    def test_timeout(self):
        r,calls=self.play([metadata(6),metadata(7,1,0,15000)])
        self.assertEqual((r['rc'],calls[-1][-1]),(124,b'v1-abort'))
    def test_bands(self):
        for c,h in [(1,2412),(14,2484),(6,2437),(36,5180),(100,5500),(165,5825)]:
            v=survey.record(entry(7,c,h,2,'5G'),7)
            self.assertEqual((v['band'],v['net'][-1]),(2 if h<3000 else 5,'unknown'))
        with self.assertRaises(ValueError):
            survey.record(entry(7,1,5180),7)
        self.assertIsNone(survey.record(entry(ssid='x\nBAD'),7))
    def test_connected_no_dladm(self):
        with patch.object(priv,'snapshot',return_value=state(A,True)),patch('survey.scan',return_value={'rc':0}) as scan:
            self.assertEqual(priv.perform('scan',{},run=Mock(side_effect=AssertionError))['rc'],0)
            scan.assert_called_once()
    def test_power_and_target_guard(self):
        prop=Mock(return_value=0)
        with patch.object(priv,'snapshot',return_value=state(A,True)):
            for act in ('on','off')*500:
                priv.perform('radio_'+act,{},prop=prop)
                self.assertEqual(prop.call_args.args,(b'_ax217_action',('v1-'+act).encode()))
            req=dict(net=B,auto=True,pmk='1'*64,switch_from=C)
            self.assertEqual(priv.perform('wpa',req,prop=prop)['rc'],18)
            req['switch_from']=A
            self.assertEqual(priv.perform('wpa',req,prop=prop)['rc'],0)

class Probes(unittest.TestCase):
    def test_bound(self):
        for kind in (socket.SOCK_DGRAM,socket.SOCK_STREAM):
            sock=Mock()
            sock.getsockopt.return_value=12
            sock.getsockname.return_value=('192.0.2.18',7)
            with patch.object(sys,'platform','sunos5'),patch.object(socket,'if_nametoindex',return_value=12),patch.object(socket,'socket',return_value=sock):
                reach.connect(state(A,True),'192.0.2.1',53,kind,1)
                self.assertEqual(sock.setsockopt.call_args.args,(socket.IPPROTO_IP,0x41,12))
                self.assertEqual(sock.bind.call_args.args,(('192.0.2.18',0),))
                sock.getsockopt.return_value=99
                with self.assertRaises(reach.Unbound):
                    reach.connect(state(A,True),'192.0.2.1',53,kind,1)
                sock.close.assert_called_once()
                self.assertEqual(sock.connect.call_count,1)
    def test_classifier(self):
        for results,expect in [(('internet','internet'),'internet'),(('unreachable','internet'),'partial'),
                (('dns_down','unreachable'),'unknown'),(('dns_down',)*2,'dns_down'),
                (('unreachable',)*2,'unreachable'),(('portal_possible','unreachable'),'portal_possible')]:
            with patch.object(sys,'platform','sunos5'),patch('reach.servers',return_value=['192.0.2.1']),patch('reach.route',return_value='iwx'),patch('reach.one',side_effect=results),patch('reach.system',return_value='8.8.8.8'),patch('reach.resolve',return_value='8.8.8.8'),patch('reach.tls',return_value='internet' if results==('internet','internet') else 'dns_down' if results==('dns_down',)*2 else 'unreachable'),patch('reach.command',return_value=(0,'')):
                self.assertEqual(reach.check(state(A,True))['probe'],expect)
    def test_tls_and_dns(self):
        with patch('reach.resolve',return_value='8.8.8.8'),patch('reach.secure',side_effect=reach.ssl.SSLCertVerificationError):
            self.assertEqual(reach.one(state(A,True),'example.com',[]),'tls_error')
        q=reach.question('example.com')
        data=struct.pack('!6H',9,0x8180,1,1,0,0)+q+bytes.fromhex('c00c0001000100000022000401020304')
        self.assertEqual(reach.answer(data,9,q),'1.2.3.4')
        with self.assertRaises(ValueError):
            reach.answer(data,10,q)
        for i in range(len(data)):
            with self.assertRaises(ValueError):
                reach.answer(data[:i],9,q)
        rnd=random.Random(217)
        for _ in range(5000):
            try:reach.answer(data[:12]+q+rnd.randbytes(rnd.randrange(40)),9,q)
            except ValueError:pass
    def test_gateway(self):
        with patch.object(sys,'platform','sunos5'),patch('reach.servers',return_value=['192.0.2.1']),patch('reach.route',return_value='iwx'),patch('reach.system',return_value=None),patch('reach.one',return_value='unreachable'),patch('reach.command',return_value=(0,'iwx0 192.0.2.1 (incomplete)')):
            self.assertEqual(reach.check(state(A,True))['probe'],'gateway_down')
    def test_worker_stale(self):
        e=threading.Event()
        w=reach.Watch(lambda:0,lambda s:e.wait(2) and dict(probe='internet'))
        for _ in range(2000):
            w.tick(state(A,True),True,Mock())
        self.assertTrue(w.busy)
        w.tick(state(B,True),False,Mock())
        e.set()
        for _ in range(300):
            if w.out.qsize():break
            time.sleep(.002)
        w.tick(state(B,True),False,Mock())
        self.assertFalse(w.key or w.busy)
        self.assertEqual(w.status,'unknown')
    def test_hysteresis(self):
        t=0
        w=reach.Watch(lambda:t, lambda s:dict(probe='unreachable'))
        for i in range(5):
            w.tick(state(A,True),True,Mock())
            for _ in range(100):
                if w.out.qsize():break
                time.sleep(.002)
            w.tick(state(A,True),True,Mock())
            self.assertEqual(w.prolonged(),i==4)
            t+=30
        w.tick(state(B,True),False,Mock())
        self.assertFalse(w.prolonged())

class Policy(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.h=Path(self.temp.name)
        s=self.s=Sim(self.h)
        s.s=state(A,True,survey=survey.meta(lambda n:metadata()))
        c=s.c
        c.settings.set('switch',True)
        s.tick(130)
        w=c.watch
        w.reset(reach.identity(s.s))
        w.due=250
        w.status='unreachable'
        w.failures=5
        w.first=0
        w.last=130
        c.scan_due=300
        def call(n,**kw):
            r=s.call(n,**kw)
            if n=='scan':
                r.update(source='umac')
            if n=='wpa':
                s.s.update(lease_id='different')
            return r
        c.call=call
    def test_switch(self):
        s=self.s
        s.run()
        self.assertEqual(s.ops('wpa'),[B])
        self.assertTrue(s.new().switch_due>s.t)
        self.assertTrue(s.c.prefs['switch'])
        self.assertFalse('switch' in json.loads(s.c.settings.path.read_text()) if s.c.settings.path.exists() else False)
    def test_preserve_no_alternative(self):
        s=self.s
        s.aps=[row(A),row(D),row(E)]
        s.run()
        self.assertFalse(s.muts())
    def test_dns_portal_transient(self):
        for p in ('internet','unknown','dns_down','gateway_down','temporary','portal_possible'):
            self.s.c.watch.status=p
            self.s.run()
            self.assertFalse(self.s.muts())
    def test_manual(self):
        self.s.p.manual(True)
        self.s.run()
        self.assertFalse(self.s.muts())
    def test_short_loss(self):
        s=self.s
        s.c.settings.set('external',False)
        s.run()
        s.s=state()
        s.run()
        self.assertFalse(s.muts())
        s.tick(5)
        s.run()
        self.assertEqual(s.ops('wpa'),[A])
    def test_queue(self):
        c=self.s.c
        for _ in range(10000):
            c.submit('scan')
        self.assertEqual(c.seq,1)
        c.submit('power_off')
        self.assertEqual(c.pending[0],'power_off')
    def test_fault_history(self):
        old=storage.private(self.h/'.local/share/ax101-216')
        for n in ('events','events.1'):
            (old/n).write_text('{"event":"sample"}\n')
            (old/n).chmod(0o644)
        self.assertEqual(telemetry.history(old,os.getuid(),0o600),([],2))
        j=telemetry.Journal(self.h/'.local/share/ax101-217',boot=('a'*12,7))
        for _ in range(5000): self.assertTrue(j('probe',password='SECRET',probe='internet'))
        with patch.object(telemetry,'boot_id',return_value=('a'*12,7)):
            text=telemetry.report(self.h,system=self.h/'absent',run=lambda *_:(127,'')).read_text()
        self.assertEqual(text.splitlines()[0],'AX101 RUN217 / Tray 1.4.13 RUN217-RC5-TL57')
        self.assertIn('TRAY=available',text)
        self.assertIn('metadata_or_errno_',text)
        self.assertNotIn('SECRET',text)
        self.assertLessEqual(len(list(j.dir.glob('events*'))),4)
        self.assertIn('rejected=2',text)
        for n in old.glob('events*'):self.assertEqual(n.stat().st_mode&0o777,0o644)

    def test_ip_repair_is_bounded(self):
        sim=self.s
        sim.s=state(A,survey=survey.meta(lambda n:metadata()),lease='UNKNOWN')
        sim.c.scan_due=0
        sim.run()
        for i in range(25):
            sim.tick(4)
            sim.run()
        self.assertEqual(len(sim.ops('dhcp')),1)
        self.assertFalse(sim.ops('wpa') or sim.ops('renew'))
    def test_missing_route_bound_no_reauth(self):
        sim=self.s
        sim.s['route']=False
        sim.s['gateway']=''
        sim.c.scan_due=0
        sim.run()
        for i in range(14):
            sim.tick(4)
            sim.run()
        self.assertFalse(sim.muts())
    def test_disabled_persistent(self):
        sim=self.s
        sim.c.settings.set('enabled',False)
        sim.s=state(survey={'disabled':True,'device_running':False})
        sim.new()
        for _ in range(1000):
            sim.run()
            sim.tick(4)
        self.assertTrue(sim.c.power_confirmed)
        self.assertFalse(sim.muts() or sim.ops('scan'))
    def test_disconnected_late_status(self):
        sim=self.s
        sim.c.settings.set('external',False)
        sim.s=state(A,survey={'disabled':False},lease='INIT_REBOOT')
        sim.run()
        sim.tick(8)
        sim.s=state(A,True,survey={'disabled':False})
        sim.run()
        self.assertFalse(sim.muts())
    def test_freshness_block(self):
        sim=self.s
        sim.c.settings.set('external',False)
        sim.c.call=sim.call
        sim.run('scan')
        self.assertTrue(sim.c.stale)
        self.assertFalse(sim.c.fresh(B))
    def test_stale_eviction(self):
        sim=self.s
        sim.c.settings.set('external',False)
        sim.run('scan')
        self.assertTrue(sim.c.aps)
        sim.tick(121)
        sim.run()
        self.assertFalse(sim.c.aps)
    def test_wrong_abi(self):
        sim=self.s
        sim.s['survey']=None
        sim.c.scan_due=0
        sim.run('scan')
        self.assertFalse(sim.ops('scan') or sim.muts())
    def test_off_during_scan(self):
        sim=self.s
        sim.c.settings.set('external',False)
        from controller import Cancelled
        def call(n,**kw):
            if n=='scan':
                sim.c.submit('power_off')
                return dict(rc=0,source='umac',aps=sim.aps)
            return sim.call(n,**kw)
        sim.c.call=call
        with self.assertRaises(Cancelled):
            sim.run('scan')
        self.assertFalse(sim.c.scanning or sim.c.aps or sim.muts())

    def test_idle_cadence_day(self):
        sim=self.s
        sim.c.settings.set('external',False)
        sim.c.scan_due=0
        sim.c.visible=False
        sim.c.smf_due=1e9
        for _ in range(21600):
            sim.run()
            sim.tick(4)
        self.assertEqual(len(sim.ops('scan')),288)
        self.assertFalse(sim.muts())
        sim.c.visible=True
        sim.c.scan_due=0
        for i in range(150):
            sim.run()
            sim.tick(4)
        self.assertEqual(len(sim.ops('scan')),288+38)
        self.assertFalse(sim.muts())
    def test_no_switch_on_change_during_survey(self):
        sim=self.s
        original=sim.c.call
        def call(n,**kw):
            if n=='scan':
                sim.s=state(C,True,survey=survey.meta(lambda n:metadata()))
            return original(n,**kw)
        sim.c.call=call
        sim.run()
        self.assertFalse(sim.muts())
    def test_lost_stale_lease(self):
        sim=self.s
        sim.c.settings.set('external',False)
        sim.s=state(A,survey=survey.meta(lambda n:metadata()),lease='INIT_REBOOT')
        sim.c.scan_due=0
        for i in range(28):
            sim.run()
            sim.tick(4)
        self.assertEqual(sim.muts(),['renew'])
        sim.s=state(A,True,survey=survey.meta(lambda n:metadata()))
        sim.run()
        self.assertTrue(manager.ready(sim.s))
        self.assertEqual(sim.muts(),['renew'])
    def test_no_self_roam_across_restart(self):
        sim=self.s
        sim.run()
        self.assertEqual(sim.ops('wpa'),[B])
        sim.new()
        sim.c.smf_due=1e10
        sim.s.update(survey=survey.meta(lambda n:metadata()))
        w=sim.c.watch
        w.reset(reach.identity(sim.s))
        w.due=1000
        w.status='unreachable'
        w.failures=9
        w.last=sim.t
        w.first=0
        sim.run()
        self.assertEqual(sim.ops('wpa'),[B])
    def test_health_manual_deactivation(self):
        sim=self.s
        sim.c.settings.set('external',False)
        sim.c.watch.probe=Mock(side_effect=AssertionError)
        sim.run('check')
        sim.run()
        self.assertFalse(sim.c.watch.busy)
        sim.c.watch.probe.assert_not_called()
        self.assertFalse(sim.muts())
    def test_auth_failure_preserves(self):
        sim=self.s
        sim.s=state(survey=survey.meta(lambda n:metadata()))
        sim.c.scan_due=0
        sim.c.settings.set('external',False)
        sim.rejected=[A,B,C]
        before=sim.p.get(A)
        for i in range(80):
            sim.run()
            sim.tick(4)
        self.assertEqual(before,sim.p.get(A))
        self.assertGreater(len(sim.ops('wpa')),2)
        self.assertLess(len(sim.ops('wpa')),30)

if __name__=='__main__':
    unittest.main(verbosity=2)
