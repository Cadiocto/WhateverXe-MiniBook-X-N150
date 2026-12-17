#!/usr/bin/env python3
"""Independent acceptance contracts, real RUN216 Python modules, synthetic system replies.
Usage: python3 tl_review_tests.py /path/to/ax101-run216
No system calls to target networking, root or hardware. FAIL means contract violated.
"""
import sys, tempfile, unittest
from pathlib import Path
ROOT=Path(sys.argv.pop(1)).resolve()
sys.path[:0]=[str(ROOT/'app'),str(ROOT/'install')]
import axio,controller,storage,telemetry
A=['Lab','02:11:22:33:44:55','wpa']
B=['Other','02:11:22:33:44:66','wpa']

def state(net=None,good=False,**kw):
    s=dict(present=True,net=net,managed=False,config='dhcp',ip=good,route=good,
           lease='BOUND' if good else 'INIT_REBOOT',lease_id='old' if good else '',
           tentative=False,gateway='192.0.2.1',address='192.0.2.9' if good else '')
    s.update(kw);return s

class Review(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.p=storage.Profiles(Path(tmp.name));self.p.save(A,'a'*64)
        self.t=0;self.events=[];self.actions=[];self.logs=[];self.status=lambda:state();self.rc=0
    def tick(self,n):self.t+=n
    def make(self):
        def call(n,**d):
            self.actions.append((self.t,n))
            if n=='status':return dict(rc=0,state=self.status())
            return dict(rc=self.rc)
        return controller.Controller(self.p,lambda g,k,s,e:self.events.append((k,s)),
            lambda k,**d:self.logs.append((k,d)),call,lambda:self.t,self.tick)
    def test_TL01_long_outage_then_ap_returns(self):
        c=self.make()
        for _ in range(12):c.work(0,'poll',());self.tick(20)
        self.assertEqual(sum(n=='wpa' for t,n in self.actions),3)
        before=len(self.actions)
        # AP returns; joining is possible on the next WPA request.
        self.status=lambda:state(A,True) if any(n=='wpa' for _,n in self.actions[before:]) else state()
        for _ in range(60):c.work(0,'poll',());self.tick(20)
        self.assertIn('ready',[k for k,s in self.events],f'blocked={c.blocked}, WPA requests after return={sum(n=="wpa" for t,n in self.actions[before:])}')
    def test_TL02_restart_during_unconfirmed_lease(self):
        c=self.make();self.p.save(B,'b'*64)
        self.status=lambda:state(B,True)
        # Drive the actual join logic from A to B while the OS retains A's lease.
        c.connect(0,state(A,True),B)
        self.assertIsNotNone(c.pending_lease)
        self.assertFalse(axio.usable(c.sample(0)))
        # Restart Tray: the exact same OS state no longer carries pending_lease.
        self.events.clear();new=self.make();new.work(0,'poll',())
        observed=self.events[-1][1]
        self.assertFalse(axio.usable(observed),'new instance treats the same unconfirmed old lease as usable')
    def test_TL03_renew_error_but_fresh_bound(self):
        c=self.make()
        self.status=lambda:state(A,True,lease_id='fresh' if any(n=='renew' for _,n in self.actions) else 'old')
        self.rc=124
        c.work(0,'renew',())
        k,s=self.events[-1];self.assertTrue(axio.usable(s));self.assertEqual(s['lease_id'],'fresh')
        self.assertNotEqual(k,'renew_failed','helper timed out, but fresh BOUND for same AP is verified')
    def test_TL04_missing_driver_never_notifies(self):
        c=self.make();self.status=lambda:state(present=False)
        for _ in range(30):c.work(0,'poll',());self.tick(4)
        self.assertTrue(any(k in ('unavailable','failed') for k,s in self.events),'no user-facing failure after 120 seconds of missing iwx0')
    def test_TL05_kernel_event_eviction_replays(self):
        # This is a monitor algorithm check: production monitor() with mocked system sources.
        import threading
        from unittest.mock import patch
        rows=[]
        class J:
            epoch=1
            def __init__(self,*a):pass
            def __call__(self,event,**kw):rows.append((event,kw))
        # Distinct repeated valid kernel lines, all within the monitor's 128 KiB tail budget.
        data='\n'.join('Dec 16 01:02:03 iwx0: ax216 alive attempt=%d err=11 irq=0'%i for i in range(1025))
        flag=threading.Event();waits=[]
        def wait(t):
            waits.append(t)
            if len(waits)==2:flag.set()
        flag.wait=wait
        with patch.object(telemetry,'Journal',J),patch('signal.signal'),patch('threading.Event',return_value=flag),patch.object(telemetry,'command',return_value=(0,'')),patch.object(telemetry,'tail',return_value=data),patch.object(telemetry,'snapshot',return_value=state()),patch.object(telemetry,'health',return_value={}):telemetry.monitor()
        n=sum(e=='kernel' for e,_ in rows)
        self.assertEqual(n,1025,'unchanged log tail emitted again: '+str(n))
    def test_TL06_missing_meta_can_pass(self):
        # An absent RUN216-specific property currently does not invalidate positive Wi-Fi status.
        wifi=r'iwx0:connected:Lab:02\:11\:22\:33\:44\:55:wpa:good:6Mb'
        s=axio.decode(wifi,'iwx0/v4:dhcp:ok:192.0.2.9/24','iwx0 BOUND','default 192.0.2.1 UG 1 5 iwx0','disabled','')
        self.assertFalse(axio.usable(s),'RUN216 readiness accepted without RUN216-specific property')
if __name__=='__main__':unittest.main(verbosity=2)
