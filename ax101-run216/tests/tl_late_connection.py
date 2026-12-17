#!/usr/bin/env python3
"""Production Tray controller tests; synthetic replies, no network/privilege calls.
Run: python3 tl_late_connection.py /path/to/ax101-run216
"""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(ROOT/'app'))
import axio,controller,storage
A=['Lab','02:11:22:33:44:55','wpa']
B=['Other','02:11:22:33:44:66','wpa']

def state(net=None,good=False):
    return dict(present=True,abi=True,net=net,managed=False,config='dhcp',ip=good,
                route=good,lease='BOUND' if good else 'PRE_BOUND',
                lease_id='fresh' if good else '',tentative=False,
                gateway='192.0.2.1',address='192.0.2.9' if good else '')

class Review(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup)
        self.p=storage.Profiles(Path(td.name));self.p.save(A,'a'*64)
        self.t=0;self.events=[];self.calls=[];self.logs=[];self.rc=0
        self.status=lambda:state()
        def call(n,**d):
            self.calls.append(n)
            if n=='status':return dict(rc=0,state=self.status())
            return dict(rc=self.rc if n=='wpa' else 0)
        self.c=controller.Controller(self.p,lambda g,k,s,e:self.events.append((k,s)),
                    lambda k,**d:self.logs.append((k,d)),call,lambda:self.t,self.tick)
    def tick(self,n):self.t+=n
    def terminal(self):return self.events[-1]
    def keys(self):return [k for k,_ in self.events]
    def test_TL10_manual_timeout_but_target_ready(self):
        self.rc=124
        self.status=lambda:state(A,True)
        self.c.connect(0,state(),A)
        k,s=self.terminal()
        self.assertTrue(axio.usable(s))
        self.assertEqual(k,'ready','target is already confirmed but UI reports '+k)
        self.assertNotIn('join_failed',self.keys())
    def test_TL10_last_auto_attempt_error_but_target_ready(self):
        self.rc=126;self.c.retry=2
        self.status=lambda:state(A,True)
        self.c.connect(0,state(),A,auto=True)
        k,s=self.terminal()
        self.assertTrue(axio.usable(s))
        self.assertEqual(k,'ready','third auto attempt reports '+k+' with confirmed local Wi-Fi')
        self.assertNotIn('join_failed',self.keys())
    def test_TL11_late_bound_after_timeout_notifies_once(self):
        self.status=lambda:state(A)
        self.c.connect(0,state(),A,auto=False)
        self.assertEqual(self.terminal()[0],'dhcp_timeout')
        self.status=lambda:state(A,True)
        for _ in range(5):
            self.tick(4);self.c.work(0,'poll',())
        self.assertEqual(self.keys().count('ready'),1,'late recovery must notify once; events='+str(self.keys()))
        self.assertEqual(self.calls.count('wpa'),1)
    def test_control_wrong_target_not_success(self):
        self.rc=124;self.status=lambda:state(B,True)
        self.c.connect(0,state(),A)
        self.assertNotIn('ready',self.keys())
    def test_control_explicit_rekey_error_never_saves_old_connection(self):
        self.rc=124;self.status=lambda:state(A,True)
        self.c.connect(0,state(A,True),A,'new-test-password',True)
        self.assertEqual(self.p.get(A),'a'*64)
        self.assertNotIn('ready',self.keys())
    def test_control_no_duplicate_healthy_notifications(self):
        self.status=lambda:state(A,True)
        for _ in range(5):
            self.tick(4);self.c.work(0,'poll',())
        self.assertLessEqual(self.keys().count('ready'),1)
        self.assertNotIn('wpa',self.calls)
if __name__=='__main__':unittest.main(verbosity=2)
