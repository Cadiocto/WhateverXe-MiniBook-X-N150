"""Actual association, ownership, path decision and privileged request on a model."""
import tempfile,unittest
from unittest.mock import patch
from fixtures import A,B,C,D,row
from test_rc5 import Bench,port
import priv

M=[C[0],'02:09:00:00:01:02','wpa']
N=[C[0],'02:09:00:00:02:03','wpa']

class Binding(unittest.TestCase):
    def bench(self,join=True):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        gate=patch('reach.threading.Thread.start')
        gate.start()
        self.addCleanup(gate.stop)
        b=Bench(temp.name)
        self.addCleanup(b.c.close)
        b.aps[:]=[row(A),dict(row(M),psk=True)]
        if join:
            b.run('join',M)
            self.assertEqual(b.s['net'],M)
        b.access='arp'
        return b

    def test_owner_limited_to_successful_login(self):
        for logged_in in (False,True):
            b=self.bench(logged_in)
            if not logged_in:
                b.s=port(M,4)
                b.c.record(0,b.s,True,True)
            self.assertEqual(b.check()['probe'],'gateway_down')
            self.assertNotIn('invalidate',b.steps)
            b.tick()
            b.check()
            self.assertEqual(b.steps.count('invalidate'),int(logged_in))
            self.assertNotIn(M[1],b.p.all())
            self.assertEqual(b.check()['probe'],'internet' if logged_in else 'gateway_down')

    def test_no_inheritance(self):
        for case in ('other_key','duplicate','conflict','new_exact','same_name','old','expired','cached',
                     'partial','psk','external','pending','disabled','port','stops','manual','restart'):
            with self.subTest(case=case):
                b=self.bench()
                b.check()
                b.tick()
                m=b.c
                if case=='other_key': b.p.save(C,'2'*64)
                if case=='duplicate': b.p.save(N,'1'*64)
                if case=='conflict': b.p.save(N,'3'*64)
                if case=='new_exact': b.p.save(M,'3'*64)
                if case=='same_name': b.s['net']=N
                if case=='old': b.tick(45)
                if case=='expired':
                    b.tick(125)
                    m.scan_time=b.t
                if case=='cached': m.cached=True
                if case=='partial': m.partial=True
                if case=='psk': b.aps[1]['psk']=False
                if case=='external': m.prefs['external']=False
                if case=='pending': m.pending=('join',(A,))
                if case=='disabled': b.s['survey']['disabled']=True
                if case=='port': b.s['port_valid']=False
                if case=='stops': b.s['stops']+=1
                if case=='manual': b.p.manual(True)
                if case=='restart':
                    m.close()
                    m=b.new()
                    m.prefs['refresh']=False
                    m.aps=b.aps
                    m.scan_time=b.t
                    m.source='umac'
                    m.stale=False
                for _ in range(3):
                    b.check()
                    b.tick()
                self.assertNotIn('invalidate',b.steps)
                self.assertFalse(b.ops('open') or b.ops('radio_off'))

    def test_before_helper(self):
        b=self.bench()
        b.check()
        b.tick()
        orig=b.c.sample
        def changed(g):
            s=orig(g)
            if b.c.path_seen and b.c.path_seen[1]>3:
                b.p.forget(C)
            return s
        b.c.sample=changed
        b.check()
        self.assertNotIn('invalidate',b.steps)
        self.assertNotIn(C[1],b.p.all())

    def test_no_second_attempt_when_still_down(self):
        b=self.bench()
        b.stuck=True
        for _ in range(8):
            self.assertEqual(b.check()['probe'],'gateway_down')
            b.tick()
        self.assertEqual(b.steps.count('invalidate'),1)
        self.assertEqual(b.ops('wpa'),[M])
        self.assertFalse(b.c.prefs['switch'])

if __name__=='__main__':
    unittest.main(verbosity=2)
