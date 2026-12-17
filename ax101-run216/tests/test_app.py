import os,sys,json,time,subprocess,tempfile,threading,unittest,random,io,contextlib
from pathlib import Path
from unittest.mock import patch,Mock
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'app'),str(ROOT/'install')]
import axio,controller,storage,telemetry,priv
A=['Lab:west','02:11:22:33:44:55','wpa']
B=['Lab:west','02:11:22:33:44:66','wpa']
OPEN=['Guest','02:11:22:33:44:77','none']
RAW=r'iwx0:connected:Lab\:west:2\:11\:22\:33\:44\:55:wpa:good:6Mb'
IP='iwx0/v4:dhcp:ok:192.0.2.9/24'
RT='default 192.0.2.1 UG 1 5 iwx0'
CANARY='Synthetic-DO-NOT-EXPORT'
def state(net=None,good=False,**kw):
    d=dict(present=True,net=net,managed=False,config='dhcp',ip=good,route=good,
           lease='BOUND' if good else 'INIT_REBOOT',lease_id='new' if good else '',
           tentative=False,gateway='192.0.2.1')
    d.update(kw)
    return d

class Test(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.p=storage.Profiles(self.home)
        self.p.save(A,'a'*64)
        self.t=0
        self.actions=[];self.log=[];self.messages=[]
        self.status=lambda:state()
        self.rc=0
        def call(n,**d):
            self.actions.append((self.t,n))
            if n=='status':
                return dict(rc=0,state=self.status())
            return dict(rc=self.rc)
        self.c=controller.Controller(self.p,lambda g,k,s,e:self.messages.append(k),
                 lambda k,**d:self.log.append(k),call,lambda:self.t,self.tick)
    def tick(self,n):
        self.t+=n
    def connect(self,s=None,*args):
        self.c.connect(0,s or state(),A,*args)
    def test_ip_is_not_association(self):
        s=axio.decode('iwx0:disconnected:::::',IP,'iwx0 BOUND',RT,'disabled')
        self.assertTrue(s['ip']);self.assertFalse(axio.usable(s))
    def test_escaped(self):
        s=axio.decode(RAW,IP,'iwx0 BOUND',RT,'disabled','1-1-36-5180')
        self.assertEqual(s['net'],A)
        self.assertTrue(axio.usable(s))
        self.assertEqual(s['freq'],5180)
        self.assertEqual(axio.networks(RAW.replace(':connected',''))[0]['net'],A)
    def test_link_dropped_mid_sample(self):
        self.assertFalse(axio.decode(RAW,IP,'iwx0 BOUND',RT,'disabled','0-0-0-0')['present'])
    def test_dhcp_matrix(self):
        for ip in [IP,IP.replace('ok','tentative'),IP.replace('192.0.2.9','0.0.0.0'),IP.replace('dhcp','static')]:
            for lease in axio.PENDING|axio.LEASE|{'UNKNOWN'}:
                for route in [RT,RT.replace('iwx0','igb0'),'']:
                    s=axio.decode(RAW,ip,'iwx0 '+lease,route,'disabled','1-1-36-5180')
                    self.assertEqual(axio.usable(s),ip==IP and lease in axio.LEASE and route==RT)
    def test_late_wpa(self):
        self.status=lambda:state(A if self.t>8 else None,self.t>=15,lease='BOUND' if self.t>=15 else 'UNKNOWN')
        self.connect()
        self.assertGreater(dict((a,t) for t,a in self.actions)['dhcp'],8)
        self.assertEqual(self.messages[-1],'ready')
    def test_auth_failure_no_dhcp(self):
        self.connect()
        self.assertFalse(any(n in ('dhcp','renew') for t,n in self.actions))
        self.assertEqual(self.messages[-1],'auth_timeout')
    def test_wrong_bssid(self):
        self.status=lambda:state(B,True)
        self.connect()
        self.assertEqual(self.messages[-1],'mismatch')
    def test_wrong_ssid(self):
        self.status=lambda:state(['Other',A[1],'wpa'],True)
        self.connect()
        self.assertEqual(self.messages[-1],'mismatch')
    def test_switched_stale_ip(self):
        self.status=lambda:state(A,True,lease_id='old')
        old=self.c.call
        self.c.call=lambda a,**d:dict(rc=124) if a=='renew' else old(a,**d)
        self.connect(state(B,True,lease_id='old'))
        self.assertNotIn('ready',self.messages)
    def test_renew_ack_is_not_bound(self):
        self.status=lambda:state(A,True,lease_id='old')
        self.connect(state(B,True,lease_id='old'))
        self.assertNotIn('ready',self.messages)
        self.assertFalse(axio.usable(self.c.sample(0)))
        self.c.work(0,'poll',())
        self.assertFalse(axio.usable(self.c.sample(0)))
        self.status=lambda:state(A,True,lease_id='fresh')
        self.assertTrue(axio.usable(self.c.sample(0)))
    def test_ack_after_new_epoch(self):
        self.status=lambda:state(A,True,lease_id='fresh' if self.t>=6 else 'old')
        self.connect(state(B,True,lease_id='old'))
        self.assertGreaterEqual(self.t,6)
        self.assertEqual(self.messages[-1],'ready')
    def test_bound_after_prebound(self):
        self.status=lambda:state(A,self.t>3,lease='BOUND' if self.t>3 else 'PRE_BOUND',lease_id='old')
        self.connect(state(B,True,lease_id='old'))
        self.assertEqual(self.messages[-1],'ready')
    def test_renew_request_does_not_confirm(self):
        self.status=lambda:state(A,True,lease_id='old')
        self.c.work(0,'renew',())
        self.assertNotIn('renewed',self.messages)
    def test_explicit_rekey_must_authenticate(self):
        self.status=lambda:state(A,True)
        self.rc=1
        self.connect(state(A,True),CANARY,True)
        self.assertEqual(self.p.get(A)=='a'*64,True)
        self.assertIn('wpa',[x[1] for x in self.actions])
        self.assertNotIn('ready',self.messages)
    def test_explicit_rekey_success(self):
        self.status=lambda:state(A,True)
        self.connect(state(A,True),CANARY,True)
        self.assertIn('wpa',[x[1] for x in self.actions])
        self.assertTrue(self.p.get(A)==storage.derive(A,CANARY))
    def test_nwam_scan_must_not_start_hardware(self):
        r=Mock(return_value=(0,''))
        with patch('priv.snapshot',return_value=state(managed=True)):
            self.assertNotEqual(priv.perform('scan',{},run=r)['rc'],0)
        r.assert_not_called()
    def test_no_ip_no_success(self):
        self.status=lambda:state(A)
        self.connect()
        self.assertEqual(self.messages[-1],'dhcp_timeout')
        self.assertEqual(sum(a=='renew' for _,a in self.actions),1)
    def test_ip_without_route(self):
        self.status=lambda:state(A,True,route=False)
        self.connect()
        self.assertNotIn('ready',self.messages)
    def test_permission_late_success(self):
        self.status=lambda:state(A,self.t>10)
        old=self.c.call
        self.c.call=lambda a,**d:dict(rc=126) if a=='renew' else old(a,**d)
        self.connect()
        self.assertIn('dhcp_error',self.log)
        self.assertEqual(self.messages[-1],'ready')
        self.assertNotIn('dhcp_timeout',self.messages)
    def test_tentative_wait(self):
        self.status=lambda:state(A,self.t>6,tentative=self.t<=6)
        self.connect()
        self.assertFalse(any(a in ('dhcp','renew') for _,a in self.actions))
    def test_existing_link(self):
        self.status=lambda:state(B,True)
        self.c.work(0,'poll',())
        self.assertEqual(self.actions,[(0,'status')])
    def test_missing_then_returns(self):
        self.status=lambda:state(present=False)
        for _ in range(10):
            self.c.work(0,'poll',())
        self.assertEqual(self.c.retry,0)
        self.status=lambda:state(A if self.t else None,True if self.t else False)
        self.c.work(0,'poll',())
        self.assertIn('ready',self.messages)
    def test_autoretry_limit(self):
        for _ in range(12):
            self.c.work(0,'poll',());self.tick(20)
        self.assertEqual(sum(a=='wpa' for _,a in self.actions),3)
        self.assertEqual(self.messages.count('auth_timeout'),1)
        first=[t for t,a in self.actions if a=='wpa']
        self.assertGreaterEqual(first[1]-first[0],16+4)
        self.assertGreaterEqual(first[2]-first[1],16+12)
        for _ in range(3600):
            self.c.work(0,'poll',());self.tick(1)
        starts=[t for t,a in self.actions if a=='wpa']
        self.assertGreater(len(starts),3)
        self.assertLessEqual(len(starts),9)
        self.assertTrue(all(b-a>=300 for a,b in zip(starts[2:],starts[3:])))
        self.assertEqual(self.messages.count('auth_timeout'),1)
    def test_reconnect(self):
        self.status=lambda:state(A,True)
        self.c.work(0,'poll',())
        self.status=lambda:state(None) if not self.t else state(A,True)
        self.c.work(0,'poll',())
        self.assertEqual(self.messages[-1],'ready')
    def test_manual(self):
        self.c.work(0,'leave',())
        self.c.work(0,'poll',())
        self.assertTrue(storage.Profiles(self.home).manual())
        self.assertNotIn('wpa',dict((a,t) for t,a in self.actions))
    def test_cancel(self):
        self.c.pause=lambda n:self.c.submit('leave')
        with self.assertRaises(controller.Cancelled):
            self.connect()
        self.assertFalse(self.c.valid(0))
    def test_serial(self):
        c=self.c
        gate=threading.Event();entered=threading.Event()
        c.pause=None
        def call(n,**d):
            self.actions.append(n)
            if n=='wpa':
                entered.set();gate.wait(2)
            return dict(rc=0,state=state())
        c.call=call
        c.submit('join',A);c.thread.start()
        self.assertTrue(entered.wait(2))
        for _ in range(500):
            c.submit('join',A);c.submit('scan')
        c.submit('leave');gate.set()
        for i in range(100):
            if 'off' in self.messages:break
            time.sleep(.01)
        c.close();c.thread.join(3)
        self.assertFalse(c.thread.is_alive())
        self.assertEqual(self.actions.count('wpa'),1)
        self.assertIn('leave',self.actions)
        self.assertNotIn('ready',self.messages)
    def test_nwam(self):
        self.connect(state(managed=True))
        self.assertFalse(self.actions)
    def test_open(self):
        self.status=lambda:state(OPEN,True)
        self.c.connect(0,state(),OPEN)
        self.assertEqual(self.messages[-1],'ready')
        self.assertEqual(self.actions[0][1],'open')
    def test_scan_empty(self):
        self.c.work(0,'scan',())
        self.assertEqual(self.messages[-1],'scanned')
        self.assertEqual(axio.networks(''),[])
    def test_helper(self):
        io=Mock(return_value=0)
        for name,data in [('open',dict(net=OPEN)),('wpa',dict(net=A,pmk='b'*64)),('leave',{})]:
            with patch('priv.snapshot',return_value=state()):
                self.assertEqual(priv.perform(name,data,prop=io)['rc'],0)
        self.assertEqual(io.call_count,3)
        with patch('priv.snapshot',return_value=state(B,True)):
            self.assertNotEqual(priv.perform('dhcp',dict(net=A))['rc'],0)
            self.assertNotEqual(priv.perform('wpa',dict(net=A,auto=True,pmk='a'*64),prop=io)['rc'],0)
        self.assertNotEqual(priv.perform('shell',{})['rc'],0)
        self.assertEqual(io.call_count,3)
    def test_helper_create(self):
        r=Mock(return_value=(0,''))
        with patch('priv.snapshot',return_value=state(A,config='missing',lease='UNKNOWN')):
            priv.perform('dhcp',dict(net=A),run=r)
        self.assertIn('-w',r.call_args.args[0])
        self.assertIn('0',r.call_args.args[0])
    def test_dhcp_guard(self):
        for s in (state(A,True),state(),state(A,tentative=True),state(A,managed=True),state(A,config='static')):
            r=Mock()
            with patch('priv.snapshot',return_value=s):
                priv.perform('dhcp',dict(net=A),run=r)
            r.assert_not_called()
    def test_timeout(self):
        self.assertEqual(axio.command([sys.executable,'-c','import time;time.sleep(2)'],.05)[0],124)
    def test_original_timeout_mechanism(self):
        # Emulate EPERM at termination, using our own short-lived child.
        start=time.monotonic()
        with patch.object(subprocess.Popen,'kill',side_effect=PermissionError()):
            with self.assertRaises(PermissionError):
                subprocess.run([sys.executable,'-c','import time;time.sleep(.12)'],timeout=.03)
        self.assertGreater(time.monotonic()-start,.11)
    def test_no_argv(self):
        with patch('controller.command',return_value=(0,'{"rc":0}')) as q:
            controller.invoke('wpa',net=A,pmk=CANARY)
            self.assertNotIn(CANARY,str(q.call_args.args[0]))
            self.assertIn(CANARY,q.call_args.args[2].decode())
    def test_old_profile(self):
        self.p.forget(A)
        f=self.p.old/(A[1].replace(':','-')+'.json')
        storage.write(f,json.dumps(dict(ssid=A[0],bssid=A[1],password=CANARY)))
        self.assertEqual(self.p.get(A),storage.derive(A,CANARY))
        self.p.save(A,self.p.get(A))
        self.assertIn(CANARY,f.read_text())
        self.assertNotIn(CANARY,next(self.p.new.glob('*.json')).read_text())
        self.p.forget(A)
        self.assertFalse(self.p.all())
    def test_profile_link(self):
        p=next(self.p.new.glob('*.json'))
        p.unlink();p.symlink_to(self.p.new/'last')
        self.assertFalse(self.p.all())
        with self.assertRaises(OSError):self.p.get(A)
    def test_profile_identity(self):
        with self.assertRaises(ValueError):self.p.get(['wrong',A[1],'wpa'])
    def test_reports(self):
        base=self.home/'.local/share/ax101-216'
        log=telemetry.Journal(base,boot=('a'*12,10))
        log('sample',state=state(A,True),exc=CANARY,pw=CANARY)
        with (base/'events').open('a') as f:
            f.write('{"event":"call","action":"'+CANARY+'"}\n{invalid')
        run=lambda args,t:(127,'')
        out=[]
        def job():
            out.append(telemetry.report(self.home,system=self.home/'absent',run=run))
        threads=[threading.Thread(target=job) for _ in range(12)]
        for t in threads:t.start()
        for t in threads:t.join()
        self.assertEqual(len(set(out)),12)
        for p in out:
            text=p.read_text()
            self.assertEqual(p.stat().st_mode&0o777,0o600)
            self.assertIn('SYSTEM=unavailable',text)
            self.assertIn('rejected=1',text)
            for x in (CANARY,A[0],A[1],'192.0.2.1'):
                self.assertNotIn(x,text)
    def test_daemon_rotation(self):
        log=telemetry.Journal(self.home/'obs',boot=('a'*12,10))
        with patch.object(telemetry,'CAP',500):
            for i in range(100):
                log('sample',op=i)
        self.assertLessEqual(len(list(log.dir.glob('events*'))),4)
        with patch('os.write',side_effect=OSError(28,'full')):
            log('sample')
        self.assertEqual(log.dropped,1)
        log('sample')
        self.assertEqual(log.dropped,0)
    def test_disk_full_during_first_key(self):
        with patch('telemetry.write',side_effect=OSError(28,'full')):
            log=telemetry.Journal(self.home/'obs',boot=('a'*12,10))
        self.assertEqual(log.dropped,1)
        log('sample',state=state(A,True))
        self.assertEqual(log.dropped,0)
        row=json.loads((log.dir/'events').read_text())
        self.assertEqual(row['skipped'],1)
        self.assertNotIn(A[0],str(row))
    def test_report_sync_error(self):
        with patch('os.fsync',side_effect=OSError(28,'full')):
            with self.assertRaises(OSError):
                telemetry.report(self.home,system=self.home/'absent',run=lambda *_:(127,''))
        self.assertFalse(list(self.home.glob('AX101-REPORT*')))
    def test_denied_source(self):
        with patch('telemetry.safe_file',side_effect=PermissionError()):
            out=telemetry.report(self.home,system=self.home/'absent',run=lambda *_:(126,''))
        data=out.read_text()
        self.assertIn('rejected=16',data)
        self.assertIn('SYSTEM=unavailable',data)
        self.assertIn('TRAY=unavailable',data)
    def test_lost_during_dhcp(self):
        self.status=lambda:state(A) if self.t<=2 else state(present=False)
        self.connect()
        self.assertEqual(self.messages[-1],'lost')
        self.assertNotIn('ready',self.messages)
    def test_cancellation_while_command_active(self):
        c=self.c
        c.pause=None
        gate=threading.Event()
        entered=threading.Event()
        def call(n,**d):
            if n=='wpa':
                entered.set()
                gate.wait(2)
            return dict(rc=0,state=state())
        c.call=call
        c.submit('join',A);c.thread.start()
        self.assertTrue(entered.wait(2))
        c.close();gate.set();c.thread.join(3)
        self.assertFalse(c.thread.is_alive())
        self.assertNotIn('ready',self.messages)
        self.assertIn('cancelled',self.log)
    def test_no_follow(self):
        log=telemetry.Journal(self.home/'obs',boot=('a'*12,10))
        p=self.home/'other';p.write_text('old')
        (log.dir/'events').symlink_to(p)
        log('sample')
        self.assertEqual(p.read_text(),'old')
    def test_kernel(self):
        r=telemetry.parse_kernel('Dec 16 01:02:03 iwx0: ax216 alive attempt=3 irq=0 err=11 '+CANARY)
        self.assertEqual(r['err'],11)
        self.assertNotIn(CANARY,str(r))
        self.assertEqual(telemetry.parse_kernel('random '+CANARY),{})
    def test_probe(self):
        for rc,body,result in ((0,'200','internet'),(0,'302','portal_possible'),(28,'','unknown')):
            calls=iter([(0,''),(0,'192.0.2.3 example.com'),(0,'interface: iwx0'),(rc,body)])
            self.assertEqual(axio.access(state(A,True),lambda *_:next(calls))['probe'],result)
        self.assertEqual(axio.access(state(A,True),lambda *_:(2,''))['dns_rc'],2)
    def test_decode_fuzz(self):
        rng=random.Random(216)
        for _ in range(3000):
            s=''.join(chr(rng.randrange(128)) for _ in range(rng.randrange(120)))
            self.assertFalse(axio.usable(axio.decode(s,s,s,s,s)))
            axio.networks(s)
    def test_passive_monitor(self):
        # Two iterations with real journaling, duplicate early kernel lines,
        # changing DHCP state, and a mocked signal at the end. No probe calls.
        path=self.home/'system'
        path.mkdir(mode=0o755)
        def command(args,timeout):
            if args==['/usr/sbin/dmesg']:
                return 0,line
            if args==['/usr/sbin/prtconf','-D']:
                return 0,'pci8086,54f0'
            self.fail('unplanned active command')
        line='Dec 16 01:02:03 iwx0: ax216 alive attempt=1 err=11 irq=0 '+CANARY
        flag=threading.Event()
        waits=[]
        def wait(t):
            waits.append(t)
            if len(waits)==2:
                flag.set()
        flag.wait=wait
        with patch.object(telemetry,'SYSTEM',path),patch('signal.signal'),patch('threading.Event',return_value=flag), \
                patch('telemetry.boot_id',return_value=('a'*12,11)),patch('telemetry.command',command), \
                patch('telemetry.tail',return_value=line),patch('telemetry.access',side_effect=AssertionError), \
                patch('telemetry.health',return_value={'dns_configured':True}), \
                patch('telemetry.snapshot',side_effect=[state(lease='PRE_BOUND'),state(A,True)]):
            telemetry.monitor()
        self.assertEqual(waits,[5,5])
        rows,bad=telemetry.history(path,os.getuid(),0o644)
        self.assertEqual(bad,0)
        self.assertEqual([r['event'] for r in rows],['boot','start','kernel','health','sample','health','sample','stop'])
        self.assertEqual([r['lease'] for r in rows if 'lease' in r],['PRE_BOUND','BOUND'])
        self.assertTrue(rows[3]['pci_seen'])
        self.assertEqual(rows[2]['err'],11)
        self.assertNotIn(CANARY,str(rows))
    def test_address_correlation(self):
        path=self.home/'obs'
        log=telemetry.Journal(path,boot=('a'*12,10))
        for ip,lease in [(IP,'one'),(IP,'two'),(IP.replace('2.9','2.7'),'two')]:
            log('sample',state=axio.decode(RAW,ip,'iwx0 BOUND\nBegan = '+lease,RT,'disabled','1-1-36-5180'))
        rows,bad=telemetry.history(path,os.getuid(),0o600)
        self.assertEqual(bad,0)
        self.assertEqual(len(rows),3)
        for name,count in [('address_tag',2),('gateway_tag',1),('lease_tag',2),('network',1)]:
            self.assertEqual(len({z[name] for z in rows}),count)
        for value in ('192.0.2.',A[0],A[1],'"one"','"two"'):
            self.assertNotIn(value,(path/'events').read_text())
    def test_boot_history(self):
        path=self.home/'obs'
        for i in range(6):
            log=telemetry.Journal(path,boot=(str(i)*12,i))
            log('boot',boot_time=i)
        rows,bad=telemetry.history(path,os.getuid(),0o600)
        self.assertEqual((len(rows),bad),(6,0))
if __name__=='__main__':
    unittest.main(verbosity=2)
