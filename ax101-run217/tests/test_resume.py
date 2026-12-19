"""Regression cases for defects found during the RUN217 handoff."""
import sys,unittest,struct,socket,time,threading,subprocess
from unittest.mock import patch,Mock
from fixtures import *
import reach,survey,priv
from test217 import metadata,entry

class Resume(unittest.TestCase):
    def test_dns_chain(self):
        q=reach.question('probe.invalid')
        def rr(name,typ,data):
            return name+struct.pack('!HHIH',typ,1,1,len(data))+data
        ptr=b'\xc0\x0c'
        cname=b'\x05alias\xc0\x12'
        a=rr(cname,1,b'\x01\x02\x03\x04')
        def parse(*rows):
            return reach.answer(struct.pack('!6H',9,0x8180,1,len(rows),0,0)+q+b''.join(rows),9,q)
        self.assertEqual(parse(rr(ptr,5,cname),a),'1.2.3.4')
        with self.assertRaises(ValueError):parse(a)
        with self.assertRaises(ValueError):parse(rr(ptr,5,ptr),a)
        with self.assertRaises(ValueError):parse(rr(b'\xc0\xff',1,b'abcd'))
        with self.assertRaises(ValueError):parse(rr(ptr,5,cname),a,b'\xc0')
    def test_local_error_is_not_internet_failure(self):
        with patch('reach.resolve',return_value='8.8.8.8'),patch('reach.secure',side_effect=PermissionError()):
            self.assertEqual(reach.one(state(A,True),'probe.invalid',[]),'unknown')
    def test_fine_signal(self):
        aps=[dict(row(A),strength=45),dict(row(B),strength=59)]
        self.assertEqual(manager.candidates(aps,{n[1]:n for n in (A,B)},
                         {n[1]:(True,1) for n in (A,B)},A[1],{},5)[0],B)
    def test_final_age(self):
        replies=iter([metadata(6),metadata(),entry(),metadata(age=18001)])
        self.assertNotEqual(survey.scan(lambda *a:0,lambda _:next(replies))['rc'],0)
    def test_fast_cancel(self):
        calls=[]
        data=iter([metadata(6),metadata(7,1)])
        r=survey.scan(lambda n,v:calls.append(v) or 0,lambda _:next(data),
                      pause=lambda t:None,cancelled=Mock(side_effect=[False,True]))
        self.assertEqual(calls,[b'v1-start',b'v1-abort'])
        self.assertEqual(r['source'],'cancelled')
    def test_foreground_channel(self):
        import ctypes as C
        a=survey.WlanAttr()
        self.assertEqual((C.sizeof(a),type(a).channel.offset,type(a).bssid.offset),(72,68,37))
        a.ssid=b'Mixed';a.bssid[0]=2;a.valid=0x1ff
        a.bss=1;a.mode=5;a.channel=36;a.security=3;a.signal=4
        self.assertEqual(survey.from_wlan(a)['freq'],5180)
        a.mode=4;a.channel=14
        self.assertEqual(survey.from_wlan(a)['freq'],2484)
        a.channel=36
        self.assertIsNone(survey.from_wlan(a)['band'])
        a.mode=5;a.valid=0xff
        self.assertIsNone(survey.from_wlan(a)['band'])
        a.valid=0x1ff
        lib=Mock()
        lib.dladm_open.return_value=lib.dladm_name2info.return_value=0
        def deliver(handle,link,arg,cb):
            self.assertEqual(cb(None,C.pointer(a)),1)
            return 0
        lib.dladm_wlan_scan.side_effect=deliver
        with patch.object(C,'CDLL',return_value=lib):
            res=survey.foreground(lambda:False)
        self.assertEqual(res['aps'][0]['freq'],5180)
        self.assertEqual(res['aps'][0]['net'][2],'wpa')
        lib.dladm_close.assert_called_once()
        a.bss=2
        self.assertIsNone(survey.from_wlan(a))
    def test_pipe_lifetime(self):
        real=subprocess.Popen
        for cancel in (True,False):
            code="""import json,sys,select
assert json.loads(sys.stdin.readline())=={'watch':True}
cancel=bool(select.select([0],[],[],0.65)[0])
print(json.dumps(dict(rc=125 if cancel else 0)))
"""
            def fake(argv,**kw):
                self.assertEqual(argv,['/usr/bin/pfexec',axio.HELPER,'scan'])
                return real([sys.executable,'-I','-c',code],**kw)
            with patch.object(subprocess,'Popen',side_effect=fake):
                self.assertEqual(controller.scan_helper(lambda:cancel)['rc'],125 if cancel else 0)
    def test_probe_disabled_stale(self):
        started=threading.Event()
        resume=threading.Event()
        paths=[]
        def one(s,host,ns):
            paths.append(host)
            started.set()
            resume.wait(2)
            return 'unreachable'
        with patch.object(sys,'platform','sunos5'),patch('reach.servers',return_value=['192.0.2.1']),patch('reach.route',return_value='iwx'),patch('reach.one',side_effect=one),patch('reach.command',return_value=(0,'')):
            w=reach.Watch(time.monotonic)
            w.tick(state(A,True),True,Mock())
            self.assertTrue(started.wait(2))
            w.tick(state(A,True),False,Mock())
            resume.set()
            w.out.get(timeout=3)
            self.assertEqual(len(paths),1)
    def test_abi_in_helper(self):
        fixture=Mock(return_value=state(A,True))
        with patch.object(priv,'base_snapshot',fixture,create=True),patch('survey.meta',side_effect=OSError()):
            self.assertFalse(priv.snapshot()['abi'])
            fixture.assert_called_once()
            prop=Mock(return_value=0)
            for op in ('leave','scan','radio_off','radio_on'):
                self.assertNotEqual(priv.perform(op,{},prop=prop)['rc'],0)
            prop.assert_not_called()
    def test_recover_source_when_target_drops(self):
        with tempfile.TemporaryDirectory() as td:
            sim=Sim(td)
            c=sim.c
            sim.aps=sim.aps[:2]
            sim.s=state(A,True,survey=survey.meta(lambda n:metadata()))
            c.settings.set('switch',True)
            sim.tick(130)
            w=c.watch
            w.reset(reach.identity(sim.s));w.due=250
            w.status='unreachable';w.failures=5;w.first=0;w.last=130
            def call(name,**kw):
                if name=='wpa' and kw['net']==B:
                    sim.s=state()
                    sim.rejected=[B]
                res=sim.call(name,**kw)
                if name=='wpa' and kw['net']==A:
                    sim.s.update(lease_id='fresh')
                if name=='scan':res.update(source='umac' if sim.s['net'] else 'foreground')
                sim.s.update(survey=survey.meta(lambda n:metadata()))
                return res
            c.call=call
            sim.run()
            for _ in range(8):
                sim.tick(4)
                sim.run()
            self.assertEqual(sim.ops('wpa'),[B,A])
            self.assertTrue(manager.ready(sim.s))
    def test_legacy_reject_uid(self):
        with tempfile.TemporaryDirectory() as td:
            folder=storage.private(Path(td)/'records')
            for name in ('events','events.1'):
                storage.write(folder/name,'{"event":"sample"}\n')
            issues=[]
            real=os.fstat
            def wrong(fd):
                fields=list(real(fd))
                fields[4]=os.getuid()+1
                return os.stat_result(fields)
            with patch.object(os,'fstat',side_effect=wrong):
                self.assertEqual(telemetry.history(folder,os.getuid(),0o600,issues),([],2))
            self.assertTrue(all('uid' in e['cause'] for e in issues))

if __name__=='__main__':
    unittest.main(verbosity=2)
