"""Independent RC2 integration checks. No system or radio configuration."""
import json,os,signal,sys,threading,unittest,subprocess
from pathlib import Path
from unittest.mock import patch,Mock
import test_app as old
import storage,controller,axio,telemetry,priv,setup as installer
from test_app import A,B,RAW,IP,RT,state,CANARY

class RC2(unittest.TestCase):
    setUp=old.Test.setUp
    tick=old.Test.tick
    def resume(self):
        return controller.Controller(storage.Profiles(self.home),self.c.notify,self.c.log,
                                     self.c.call,lambda:self.t,self.tick)
    def test_disconnect_over_cooldown_and_restart(self):
        for _ in range(12):
            self.c.work(0,'poll',());self.tick(20)
        self.c.work(0,'leave',())
        self.actions=[]
        for c in (self.c,self.resume()):
            for _ in range(30):
                self.tick(900);c.work(0,'poll',())
        self.assertEqual(set(a for _,a in self.actions),{'status'})
    def test_no_retry_during_working_link(self):
        for _ in range(10):
            self.c.work(0,'poll',());self.tick(20)
        self.status=lambda:state(B,True)
        self.actions=[]
        for _ in range(50):
            self.tick(300);self.c.work(0,'poll',())
        self.assertEqual(set(a for _,a in self.actions),{'status'})
    def test_guard_persist_before_cancel_and_restart(self):
        def cancel(n,**kw):
            self.assertEqual(n,'wpa')
            self.assertTrue(self.c.guard_path.exists())
            self.c.close()
            return dict(rc=0)
        call=self.c.call
        self.c.call=cancel
        with self.assertRaises(controller.Cancelled):
            self.c.connect(0,state(B,True),A)
        self.c.call=call
        data=self.c.guard_path.read_text()
        self.assertEqual(self.c.guard_path.stat().st_mode&0o777,0o600)
        for k in (A[0],A[1],B[1],CANARY,'192.0.2.1','new'):
            self.assertNotIn(k,data)
        c=self.resume()
        self.status=lambda:state(A,True)
        self.assertFalse(axio.usable(c.sample(0)))
        self.status=lambda:state(B,True)
        self.assertTrue(axio.usable(c.sample(0)))
        self.status=lambda:state(A,True)
        self.assertFalse(axio.usable(c.sample(0)))
        self.status=lambda:state(A,True,lease_id='updated')
        self.assertTrue(axio.usable(c.sample(0)))
        self.assertFalse(self.c.guard_path.exists())
        c=self.resume()
        self.actions=[]
        c.work(0,'poll',())
        self.assertEqual([a for t,a in self.actions],['status'])
    def test_guard_cannot_write_prevents_mutation(self):
        with patch('storage.write',side_effect=OSError(28,'full')):
            with self.assertRaises(OSError):
                self.c.connect(0,state(B,True),A)
        self.assertFalse(self.actions)
    def test_guard_across_boot_no_blind_success(self):
        storage.persist_guard(self.p.new,state(B,True),A,'0123456789ab')
        c=self.resume()
        self.status=lambda:state(A,True)
        self.assertFalse(axio.usable(c.sample(0)))
        self.status=lambda:state(A,lease='PRE_BOUND')
        c.sample(0)
        self.status=lambda:state(['Other',B[1],'wpa'],True)
        self.assertFalse(axio.usable(c.sample(0)))
        self.status=lambda:state(A,True)
        self.assertFalse(axio.usable(c.sample(0)))
        self.status=lambda:state(A,lease='PRE_BOUND')
        c.sample(0)
        self.status=lambda:state(A,True)
        self.assertTrue(axio.usable(c.sample(0)))
    def test_renew_late_bound_and_old_lease(self):
        self.rc=124
        self.status=lambda:state(A,True,lease_id='fresh' if self.t>=7 else 'old')
        self.c.work(0,'renew',())
        self.assertEqual(self.messages,['renewed'])
        self.assertIn('dhcp_error',self.log)
        self.assertEqual(self.t,7)
        self.c.work(0,'renew',())
        self.assertEqual(self.messages[-1],'lease_retained')
        self.assertEqual(self.t,19)
    def test_renew_lost_wrong_ap_and_timeout(self):
        for net,want in [(None,'lost'),(B,'lost'),(A,'renew_failed')]:
            self.t=0
            self.status=lambda:state(A,True) if self.t==0 else state(net)
            self.c.work(0,'renew',())
            self.assertEqual(self.messages[-1],want)
            self.assertLessEqual(self.t,12)
        self.assertNotIn('renewed',self.messages)
    def test_renew_cancel(self):
        self.status=lambda:state(A,True)
        self.c.pause=lambda n:self.c.submit('leave')
        with self.assertRaises(controller.Cancelled):
            self.c.work(0,'renew',())
        self.assertNotIn('renewed',self.messages)
    def test_missing_episodes(self):
        for i in [1,2]:
            self.status=lambda:state(present=False)
            for _ in range(100):
                self.c.work(0,'poll',());self.tick(4)
            self.assertEqual(self.messages.count('unavailable'),i)
            self.status=lambda:state(A,True)
            self.c.work(0,'poll',())
        self.assertEqual(self.log.count('recovered'),2)
        self.assertEqual(set(a for _,a in self.actions),{'status'})
    def test_abi_denies_all_mutations(self):
        for meta in ('','unknown','1-2-36-5180','1-1-256-5180','0-1-36-5180','1-0-0-0'):
            s=axio.decode(RAW,IP,'iwx0 BOUND',RT,'disabled',meta)
            self.assertTrue(s['wifi_seen'] and s['link_seen'])
            self.assertFalse(s['abi'] or axio.usable(s))
            run=Mock();io=Mock()
            with patch('priv.snapshot',return_value=s):
                for name in ('wpa','leave','scan','open','dhcp','renew'):
                    self.assertNotEqual(priv.perform(name,dict(net=A,pmk='b'*64),run,io)['rc'],0)
            run.assert_not_called();io.assert_not_called()
        s=axio.decode('iwx0:disconnected:::::',IP,'iwx0 BOUND',RT,'disabled','0-0-0-0')
        self.assertTrue(s['abi'] and s['present'])
        self.assertFalse(axio.usable(s))
    def test_command_reason_private(self):
        with patch('priv.snapshot',return_value=state(A)):
            for code,why in ((126,'permission'),(124,'timeout'),(1,'exit')):
                r=priv.perform('renew',dict(net=A),lambda *a:(code,CANARY))
                self.assertEqual((r['stage'],r['reason']),('ipadm',why))
                self.assertNotIn(CANARY,str(r))
        with patch('controller.command',return_value=(126,CANARY)):
            self.assertEqual(controller.invoke('status')['stage'],'pfexec')
    def test_unreadable_guard_no_mutation(self):
        storage.write(self.c.guard_path,'{')
        c=self.resume()
        self.status=lambda:state(A,True)
        for k in ('poll','join','renew','scan','leave'):
            c.work(0,k,())
        self.assertTrue(c.guard_error and self.p.manual())
        self.assertEqual(set(a for _,a in self.actions),{'status'})
        self.assertFalse(axio.usable(c.sample(0)))
    def test_reap_timeout(self):
        with patch('priv.os.waitpid',return_value=(0,0)) as wait,patch('priv.time.sleep'):
            self.assertFalse(priv.reap(22))
            wait.assert_called_with(22,os.WNOHANG)
            self.assertEqual(wait.call_count,50)
    def test_worker_outlives_supervisor(self):
        f=open(self.home/'control','w+b')
        priv.reserve(f.fileno())
        p=subprocess.Popen([sys.executable,'-c',
            "import sys;sys.path.insert(0,sys.argv[1]);import priv;priv.worker_lock(int(sys.argv[2]));print('held',flush=True);input()",
            str(Path(priv.__file__).parent),str(f.fileno())],
            pass_fds=(f.fileno(),),stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        try:
            self.assertEqual(p.stdout.readline(),b'held\n')
            f.close()
            with open(self.home/'control','r+b') as new:
                with self.assertRaises(OSError):priv.reserve(new.fileno())
        finally:
            p.communicate(b'\n',timeout=5)
        with open(self.home/'control','r+b') as new:priv.reserve(new.fileno())
    def test_command_exit_distinguished_from_exception(self):
        for result,why,rc,num in (
                (PermissionError(13,CANARY),'permission',126,13),
                (FileNotFoundError(2,CANARY),'missing',127,2),
                (subprocess.TimeoutExpired(CANARY,3),'timeout',124,None),
                (subprocess.CompletedProcess([],126,CANARY.encode()),'exit',126,None)):
            for layer in ('pfexec','ipadm'):
                with patch('axio.subprocess.run',side_effect=[result]),patch('priv.snapshot',return_value=state(A)):
                    out=controller.invoke('status') if layer=='pfexec' else priv.perform('renew',dict(net=A))
                self.assertEqual((out.get('stage'),out.get('reason'),out['rc'],out.get('errno')),(layer,why,rc,num))
                self.assertNotIn(CANARY,str(out))
                clean=telemetry.clean(dict(event='call',**out))
                self.assertEqual((clean['stage'],clean['reason'],clean.get('errno')),(layer,why,num))
    def test_scan_error_no_stderr(self):
        with patch('axio.subprocess.run',side_effect=PermissionError(13,CANARY)),patch('priv.snapshot',return_value=state()):
            out=priv.perform('scan',{})
        self.assertEqual((out.get('stage'),out.get('reason'),out.get('errno')),('dladm','permission',13))
        self.assertEqual(out['aps'],[])
        self.assertNotIn(CANARY,str(out))
    def test_exact_pci_group(self):
        header='    Hardware properties:\n'
        rows=["      name='%s' type=int items=1\n          value=%08x\n"%v for v in
              [('vendor-id',0x8086),('device-id',0x54f0),('subsystem-vendor-id',0x8086),('subsystem-id',0x244)]]
        good=header+''.join(rows)
        self.assertTrue(installer.pci_match(good))
        for bad in [good*2,good.replace('0244','0245'),good.replace('Hardware','Driver'),
                    header+''.join(rows[:2])+header+''.join(rows[2:]),good.replace('00008086','00008085')]:
            self.assertFalse(installer.pci_match(bad))
        with patch('setup.command',return_value=Mock(stdout=b'i386')):
            with self.assertRaises(RuntimeError):installer.platform_checks()
    def test_prebound_requires_continuous_ap(self):
        for barrier in (state(B,True),state(),state(present=False),state(A,lease='INIT_REBOOT')):
            storage.persist_guard(self.p.new,state(B,True),A,'0123456789ab')
            c=self.resume()
            self.status=lambda:state(A,lease='PRE_BOUND')
            c.sample(0)
            self.status=lambda:barrier
            c.sample(0)
            self.status=lambda:state(A,True)
            self.assertFalse(axio.usable(c.sample(0)))
            self.status=lambda:state(A,lease='PRE_BOUND')
            c.sample(0)
            self.status=lambda:state(A,True)
            self.assertTrue(axio.usable(c.sample(0)))
    def test_renew_interrupted_observation(self):
        self.rc=124
        self.status=lambda:state(A,True,lease_id='old') if not self.actions[1:] else (
            state(present=False,link_seen=True) if self.t<5 else state(A,True,lease_id='fresh'))
        self.c.work(0,'renew',())
        self.assertEqual(self.messages[-1],'renewed')
        self.assertEqual(self.t,5)
    def test_renew_no_abi_is_not_proof_of_loss(self):
        self.status=lambda:state(A,True) if not self.actions[1:] else state(present=False,link_seen=True)
        self.c.work(0,'renew',())
        self.assertEqual(self.messages[-1],'renew_failed')
    def test_rename_before_recreate(self):
        p=self.home/'messages'
        line=lambda n:'Dec 16 01:02:03 iwx0: ax216 alive attempt=%d err=11 irq=0\n'%n
        j=Mock(epoch=2,key=b'fixture',dir=self.home)
        c=telemetry.Cursor(j)
        def tick():
            try:msg=c.read(p)
            except OSError:
                c.close()
                msg=''
            c.emit(msg)
        p.write_text(line(1));tick()
        with p.open('a') as f:f.write(line(2))
        rot=self.home/'rotated'
        p.rename(rot);tick()
        with rot.open('a') as f:f.write(line(3))
        p.write_text(line(4))
        for _ in range(4):tick()
        c.close()
        self.assertEqual([r.kwargs['attempt'] for r in j.call_args_list if r.args[0]=='kernel'],[1,2,3,4])
    def test_kstat_gap_does_not_replay_dmesg(self):
        p=self.home/'messages'
        p.write_text('Dec 16 01:02:03 iwx0: ax216 alive attempt=1 err=11 irq=0\n')
        for epoch,new in ((11,True),(0,False),(11,False),(12,True),(12,False)):
            j=telemetry.Journal(self.home/'obs',boot=('a'*12,epoch))
            c=telemetry.Cursor(j)
            self.assertEqual(c.new_boot,new)
            c.emit(c.read(p));c.close()
        rows,bad=telemetry.history(j.dir,os.getuid(),0o600)
        self.assertFalse(bad)
        self.assertEqual(sum(r['event']=='kernel' for r in rows),1)
        self.assertTrue(any(r['event']=='gap' for r in rows))
    def test_persistent_cursor(self):
        folder=self.home/'journal';path=self.home/'messages'
        line=lambda n:'Dec 16 01:02:03 iwx0: ax216 alive attempt=%d err=11 irq=0\n'%n
        def start():
            j=telemetry.Journal(folder,boot=('a'*12,10))
            return telemetry.Cursor(j)
        def read(c):
            c.emit(telemetry.tail(path,c))
        path.write_text(line(1)+line(2)[:10])
        c=start();read(c);read(c);c.close()
        c=start();self.assertFalse(c.new_boot)
        read(c)
        with path.open('a') as f:f.write(line(2)[10:]+line(3)+line(3))
        read(c)
        with path.open('a') as f:f.write(line(4))
        path.rename(self.home/'rotated')
        path.write_text(line(5));read(c);read(c);read(c)
        path.write_text(line(6));read(c)
        path.write_text(line(7)+line(8));read(c);c.close()
        c=start();read(c);c.close()
        rows,bad=telemetry.history(folder,os.getuid(),0o600)
        self.assertEqual(bad,0)
        ev=[x for x in rows if x['event']=='kernel']
        self.assertEqual([r['attempt'] for r in ev],[1,2,3,3,4,5,6,7,8])
        self.assertEqual(ev[0]['boot'],'0'*12)
        self.assertTrue(any(x['event']=='gap' for x in rows))
        self.assertNotIn('iwx0',(folder/'messages.offset').read_text())
    def test_cursor_pressure(self):
        j=telemetry.Journal(self.home/'obs',boot=('a'*12,10))
        c=telemetry.Cursor(j)
        p=self.home/'messages'
        p.write_text('Dec 16 01:02:03 iwx0: ax216 alive attempt=1 err=11 irq=0\n')
        with patch('telemetry.write',side_effect=OSError(28,'full')):
            c.emit(c.read(p))
        self.assertTrue(c.dirty)
        c.emit(c.read(p));c.close()
        rows,bad=telemetry.history(j.dir,os.getuid(),0o600)
        self.assertEqual(sum(r['event']=='kernel' for r in rows),1)
        self.assertTrue(any(r['event']=='gap' for r in rows))
        self.assertTrue(c.path.exists())
    def test_cursor_flood_and_rolling_file(self):
        j=Mock(epoch=2,key=b'fixture',dir=self.home)
        c=telemetry.Cursor(j)
        p=self.home/'messages'
        p.write_text('')
        c.emit(c.read(p))
        with p.open('a') as f:
            for n in range(5000):f.write('Dec 16 01:02:03 iwx0: ax216 alive attempt=%d err=11 irq=0\n'%n)
        for _ in range(6):c.emit(c.read(p))
        c.close()
        self.assertEqual([r.kwargs['attempt'] for r in j.call_args_list if r.args[0]=='kernel'],list(range(5000)))
if __name__=='__main__':unittest.main(verbosity=2)
