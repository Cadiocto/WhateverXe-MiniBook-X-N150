import unittest,threading,time
from unittest.mock import patch
from fixtures import *
import priv

class Tests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.h=Path(td.name)
        self.s=s=Sim(self.h)
        self.c=s.c
        self.runop=s.run
    def test_auto01(self):
        s=self.s
        for size in (1,2,3,12):
            nets=[ap(i+10) for i in range(size)]
            rows=[row(n,'') for n in nets]
            opts={n[1]:(True,0) for n in nets}
            saved={n[1]:n for n in nets}
            def pick(last=None):
                return manager.candidates(rows,saved,opts,last,{},0)[0]
            rows.reverse()
            self.assertEqual(pick(),nets[0])
            self.assertEqual(pick(nets[-1][1]),nets[-1])
            rows[0]['signal']='weak'
            self.assertEqual(pick(),nets[-1])
            opts[nets[0][1]]=(True,1)
            self.assertEqual(pick(),nets[0])
        s.run('profile',A,False,0)
        s.run('profile',C,True,9)
        s.new()
        s.run()
        self.assertEqual(s.ops('wpa'),[C])
    def test_auto02(self):
        s=self.s
        s.aps=[]
        s.run()
        self.assertFalse(s.muts())
        s.aps=[row(B)]
        s.tick(25)
        s.run()
        self.assertEqual(s.ops('wpa'),[B])
    def test_auto03(self):
        s=self.s
        s.rejected=[A]
        s.run()
        self.assertEqual(s.ops('wpa'),[A])
        s.tick()
        s.run()
        self.assertEqual(s.ops('wpa'),[A,B])
        s.rejected=[]
        s.tick(1000)
        s.run()
        self.assertEqual(s.s['net'],B)
        self.assertEqual(s.ops('wpa'),[A,B])
        self.assertEqual(s.p.get(A),'1'*64)
    def test_cooldown(self):
        s=self.s
        s.rejected=[A]
        s.aps=[row(A)]
        for i in range(60):
            s.run();s.tick()
        self.assertEqual(s.ops('wpa'),[A]*3)
        s.rejected=[]
        s.tick(901)
        s.run()
        self.assertEqual(s.s['net'],A)
    def test_auto04(self):
        s=self.s
        s.aps=[row(ap(9,A[0])),row(ap(1,'Fake')),row(ap(1,A[0],'none')),row(D),row(ap(1,A[0],'unknown'))]
        s.run();s.run('join',ap(1,A[0],'none'))
        self.assertFalse(s.muts())
        self.assertEqual(s.events[-1][0],'conflict')
    def test_auto05_scan05(self):
        s=self.s
        s.s=state(C,True)
        s.c.visible=True
        for i in range(400):
            s.aps[0]['signal']='weak' if i%2 else 'excellent'
            s.run();s.tick()
        self.assertFalse(s.muts())
        self.assertEqual(len(s.ops('scan')),200)
        s.c.visible=False
        for i in range(400):
            s.run();s.tick()
        self.assertEqual(len(s.ops('scan')),200)
        s.c.close()
        self.assertFalse(s.muts())
    def test_auto06(self):
        s=self.s
        s.s=state(B,True)
        s.run()
        with patch.object(controller,'access',return_value={'probe':'unknown'}):
            s.run('check')
        for ns in [state(),state(abi=False),state(),state(B,True),state(),state(B,True,config='unknown')]:
            s.s=ns
            s.tick();s.run()
        self.assertFalse(s.muts())
        s.s=state();s.tick();s.run();s.tick();s.run()
        self.assertEqual(s.ops('wpa'),[A])
    def test_burst_after_loss(self):
        s=self.s
        s.s=state(B,True)
        s.run('refresh')
        s.s=state()
        for i in range(25):
            s.run('refresh')
        self.assertFalse(s.muts())
        s.tick()
        s.run()
        self.assertEqual(s.ops('wpa'),[A])
    def test_background_paused(self):
        s=self.s
        s.s=state(A,True)
        s.run('leave')
        s.new()
        for i in range(26):
            s.run();s.tick()
        self.assertEqual(s.muts(),['leave'])
        self.assertEqual(len(s.ops('scan')),2)
    def test_auto07_rekey_timeout(self):
        s=self.s
        s.s=state(A,True)
        s.run('scan')
        s.wpa_rc=124
        s.run('join',A,'ChangedPassword',True)
        self.assertEqual(s.events[-1][0],'join_failed')
        self.assertEqual(s.p.get(A),'1'*64)
        s.wpa_rc=0
        s.run('join',A,'ChangedPassword',True)
        self.assertEqual(s.p.get(A),storage.derive(A,'ChangedPassword'))
    def test_tl10_uncertain(self):
        s=self.s
        s.wpa_rc=125
        s.run('scan')
        s.run('join',E,'ChangedPassword',True)
        k,st,e=s.events[-1]
        self.assertEqual(k,'ready')
        self.assertTrue(e['key_unsaved'])
        self.assertNotIn(E[1],s.p.all())
    def test_tl11_late(self):
        s=self.s
        s.s=state(A)
        s.run('join',A)
        self.assertEqual(s.events[-1][0],'dhcp_timeout')
        s.s=state(A,True)
        s.run();s.run()
        self.assertEqual([x[1]['net'] for x in s.events if x[0]=='ready'],[A])
    def test_scan01_first_window(self):
        s=self.s
        s.c.visible=True
        s.run('refresh')
        self.assertEqual(s.ops('wpa'),[A])
        s.tick();s.run('scan')
        self.assertEqual(len(s.ops('scan')),2)
    def test_scan02_error(self):
        s=self.s
        s.run('scan')
        s.scan_rc=1
        s.tick(30);s.run()
        self.assertTrue(s.c.stale and s.c.aps)
        s.run('join',A)
        self.assertEqual(s.events[-1][0],'rescan')
        self.assertFalse(s.muts())
        def slow(name,**kw):
            if name=='scan':s.tick(37)
            return s.call(name,**kw)
        s.c.call=slow
        s.scan_rc=0
        s.tick(25);s.run()
        self.assertTrue(s.c.stale)
        self.assertFalse(s.muts())
    def test_scan03_guard(self):
        for opts in (dict(abi=False),dict(managed=True),dict(config='conflict'),dict(config='unknown'),dict(abi=None)):
            s=self.s
            s.s=state(**opts);s.run();s.run('scan');s.run('join',A)
        self.assertFalse(s.muts() or s.ops('scan'))
    def test_scan04_state07_helper(self):
        calls=[]
        def run(args,t):
            calls.append(args)
            return 0,'iwx0:Studio:02\\:08\\:00\\:00\\:00\\:02:wpa:very good:54:a\neth0:Bad:02\\:08\\:00\\:00\\:00\\:03:wpa:weak:54:n'
        with patch.object(priv,'snapshot',return_value=state()):
            res=priv.perform('scan',{},run)
            self.assertEqual(res['aps'][0]['net'],B)
            self.assertEqual(len(res['aps']),1)
            self.assertEqual(res['aps'][0]['band'],5)
            self.assertEqual(calls,[[axio.DL,'scan-wifi','-p','-o','LINK,ESSID,BSSID,SEC,STRENGTH,SPEED,MODE','iwx0']])
        with patch.object(priv,'snapshot',return_value=state(managed=True)):
            self.assertEqual(priv.perform('scan',{},run)['rc'],16)
        self.assertEqual(len(calls),1)
        for mode,band in [('n',None),('g',2),('a',5),('?',None)]:
            self.assertEqual(axio.networks(run([],1)[1].replace(':54:a',':54:'+mode))[0]['band'],band)
    def test_state01_exit(self):
        s=self.s
        s.s=state(B,True)
        s.run();s.c.close();s.new();s.run()
        self.assertFalse(s.muts() or s.p.manual())
    def test_state02_03(self):
        s=self.s
        s.s=state(B,True)
        s.run('leave')
        self.assertTrue(s.p.manual() and s.c.prefs['enabled'])
        s.new();s.c.visible=True
        s.run()
        self.assertEqual(len(s.ops('scan')),1)
        self.assertEqual(s.muts(),['leave'])
        s.run('resume')
        self.assertEqual(s.ops('wpa'),[A])
        s.run('leave');s.run('scan');s.run('join',B)
        self.assertFalse(s.p.manual())
        self.assertEqual(s.ops('wpa'),[A,B])
    def test_state04_slow_inflight(self):
        for stage in ['scan','wpa','renew']:
            with self.subTest(stage=stage):
                with tempfile.TemporaryDirectory() as td:
                    s=Sim(td);c=s.c
                    pause=threading.Event()
                    reached=threading.Event()
                    off=threading.Event()
                    def spy(n,**kw):
                        r=s.call(n,**kw)
                        if n=='wpa' and stage=='renew':s.s=state(A)
                        if n==stage:
                            reached.set()
                            pause.wait(3)
                        return r
                    c.call=spy
                    c.notify=lambda g,k,st,extra:off.set() if k=='disabled' else None
                    c.thread.start()
                    try:
                        self.assertTrue(reached.wait(2))
                        for i in range(500):
                            c.submit('scan');c.submit('refresh')
                        self.assertIsNone(c.pending)
                        for i in range(100):
                            c.submit('power_off');c.submit('power_on');c.submit('scan');c.submit('join',B)
                        self.assertEqual(c.pending,('power_off',()))
                        pause.set()
                        self.assertTrue(off.wait(2))
                    finally:
                        pause.set();c.close();c.thread.join(3)
                    self.assertFalse(c.thread.is_alive())
                    self.assertEqual(len(s.ops('scan')),1)
                    self.assertEqual(len(s.ops('wpa')),0 if stage=='scan' else 1)
                    self.assertFalse(s.s['net'])
                    self.assertFalse(c.prefs['enabled'])
    def test_state05_failed_power(self):
        s=self.s
        s.s=state(A,True);s.leave_rc=1
        s.run('power_off')
        self.assertFalse(s.c.power_confirmed)
        self.assertEqual(s.events[-1][0],'power_failed')
        s.leave_rc=0
        s.new();s.run()
        self.assertTrue(s.c.power_confirmed)
        s.run('scan');s.run('join',A);s.run('renew')
        self.assertEqual(s.muts(),['leave','leave'])
        self.assertFalse(s.ops('scan'))
        s.s=state(abi=False);s.run('power_on')
        self.assertEqual(s.events[-1][0],'unavailable')
        self.assertFalse(s.ops('scan'))
    def test_state06_pause(self):
        s=self.s
        s.p.manual(True)
        s.run('power_off');s.new();s.run('power_on')
        self.assertTrue(s.p.manual() and s.ops('scan'))
        self.assertFalse(s.muts())
        s.p.manual(False);s.run('power_off');s.new();s.run('power_on')
        self.assertEqual(s.ops('wpa'),[A])
    def test_profile_autostart(self):
        s=self.s
        a=self.h/desktop.AUTO
        a.parent.mkdir(parents=True)
        a.write_text(desktop.entry(True))
        for val in (False,True):
            s.run('preference','startup',val)
            self.assertEqual(s.new().prefs['startup'],val)
        a.write_text('unrelated')
        self.assertRaises(ValueError,s.run,'preference','startup',False)
        s.run('forget',B)
        self.assertNotIn(B[1],s.p.all())
    def test_log01_02(self):
        s=self.s
        f=self.h/'.local/share/ax101-216'
        log=telemetry.Journal(f,boot=('a'*12,1))
        s.c.log=log
        s.run();s.run('power_off');s.c.close()
        out=(f/'events').read_text()
        self.assertIn('"event":"candidate"',out)
        self.assertIn('"network":',out)
        calls=[]
        def run(cmd,seconds):
            calls.append(cmd)
            return 127,''
        for i in range(3):
            p=telemetry.report(self.h,system=self.h/'empty',run=run)
            text=p.read_text()
            self.assertEqual(p.stat().st_mode&0o777,0o600)
            self.assertIn('PROBES not requested',text)
            self.assertIn('1.4.3',text)
            for x in (A[0],A[1],'1'*64,'ChangedPassword'):
                self.assertNotIn(x,out+text)
        self.assertFalse(any('curl' in str(c) or 'ping' in str(c) for c in calls))
        with patch.object(telemetry,'CAP',4096):
            for i in range(400):
                log('activate',phase='secondary',password='ChangedPassword')
            self.assertEqual(len(list(f.glob('events*'))),4)
            self.assertTrue(all(p.stat().st_size<=4096 for p in f.glob('events*')))
            self.assertNotIn('ChangedPassword',(f/'events').read_text())
if __name__=='__main__':unittest.main(verbosity=2)
