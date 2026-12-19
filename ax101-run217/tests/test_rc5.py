"""RC5 offline replay. Real decisions, synthetic clock and I/O. Never contact an AP."""
import errno, json, statistics, struct, tempfile, unittest
from contextlib import ExitStack
from unittest.mock import patch, Mock
from fixtures import Sim, A, B, C, D, row, ap, manager, storage, telemetry
from test_rc2 import live
import priv, reach, controller

def port(n,epoch):
    subnet='198.51.100.' if n==C else '192.0.2.'
    s=live(n,epoch,port_valid=bool(n),address=subnet+'17',gateway=subnet+'1',
           gateways=[subnet+'1'],route_id=subnet,ack_id=str(epoch),lease_id='L'+str(epoch),
           fw_faults=0,stops=epoch,published=0,mlme=4 if n else 1,parked=not n,
           mgt_expired=0,mgt_resent=0,dns_match=False)
    if not n:
        s=empty(s)
    return s

def empty(s):
    return dict(s,address='',gateway='',gateways=[],route=False,ip=False,ack_match=False,
                lease='UNKNOWN',rcs={'dhcp':2},ack_id='',lease_id='',route_id='empty')

class Bench(Sim):
    def __init__(self,home):
        super().__init__(home)
        self.s=port(A,1)
        self.c.record(0,self.s,True,True)
        self.c.prefs.update(external=True,refresh=False)
        self.c.last_radio=A
        self.steps=[]
        self.events_at=[]
        self.ack_at=None
        self.delay=0
        self.access='ok'
        self.scan_time=0
        self.refuse=False
        self.absent=False
        self.stuck=False
        self.failassoc=None
        self.schedule=[]
        self.c.aps=self.aps
        self.c.source='foreground'
        self.c.stale=False
        self.c.scan_time=self.t
        self.c.smf_due=1e10
        self.hook=lambda:None

    def now(self,*unused):
        if self.ack_at is not None and self.t>=self.ack_at:
            self.ack_at=None
            self.s=port(self.s['net'],self.s['epoch'])
            self.steps.append('ACK')
        while self.schedule and self.t>=self.schedule[0][0]:
            _,values=self.schedule.pop(0)
            self.s.update(values)
        return self.s.copy()

    def run_os(self,cmd,seconds):
        if cmd[0]=='/usr/sbin/arp':
            flags='U' if self.access=='arp' else 'D 00:11:22:33:44:55'
            return 0,'iwx0 '+self.s['gateway']+' 255.255.255.255 '+flags
        if cmd==priv.IFC+['drop','wait','4']:
            self.steps.append('drop')
            self.s=empty(self.s)
            self.ack_at=None
            return 0,''
        if cmd==priv.IFC+['start','wait','0']:
            self.steps.append('start')
            self.s.update(lease='SELECTING',rcs={'dhcp':0})
            self.ack_at=self.t+self.delay
            return 0,''
        if cmd==[priv.IP,'refresh-addr','iwx0/v4']:
            self.steps.append('renew')
            self.s['ack_id']+='R'
            return 0,''
        raise AssertionError(cmd)

    def call(self,n,**kw):
        if n=='scan':
            self.tick(self.scan_time)
            return super().call(n,**kw)
        self.actions.append((self.t,n,kw.get('net')))
        def prop(key,value):
            assert key in (b'_wpa_psk',b'_ax217_action',b'_ax216_control')
            self.steps.append(n)
            if n=='wpa':
                if kw['net']==self.failassoc:
                    self.s=port(None,self.s['epoch'])
                    self.s.update(mlme=3,parked=False,freq=2412)
                    self.schedule=[(self.t+7.4,dict(mgt_expired=1,mgt_resent=1)),
                                   (self.t+14.917,dict(mgt_expired=2,mlme=1,parked=True))]
                else:
                    self.s=empty(port(kw['net'],self.s['epoch']+1))
            elif n in ('radio_off','radio_on','leave'):
                self.s=port(None,self.s['epoch'])
                self.s['survey'].update(disabled=n=='radio_off',device_running=False)
            return 0
        def invalidate(gw,current):
            self.hook()
            if not current() or self.refuse:
                return 16
            assert gw==self.s['gateway']
            self.steps.append('invalidate')
            if not self.stuck:
                self.access='ok'
            return 0
        with patch.object(priv,'snapshot',self.now),patch.object(priv,'discard_cache',lambda:self.steps.append('cache')), \
                patch.object(priv,'invalidate_incomplete',invalidate),patch.object(reach,'route',return_value='iwx'):
            return priv.perform(n,kw,self.run_os,prop)

    def check(self,delay=0):
        m=self.c
        w=m.watch
        state=m.sample(m.seq)
        if w.key!=reach.identity(state):
            w.reset(reach.identity(state))
        def system(host):
            if self.access=='nss':
                return None
            return '8.8.8.8'
        def transport(s,h,ip):
            if self.access=='wan':
                raise OSError(errno.ENETUNREACH,'offline')
            if self.access=='portal':
                return 'portal_possible'
            if h in reach.HOSTS:
                return 'internet' if h==reach.HOSTS[0] else 'unknown'
            return 'unreachable' if self.access in ('arp','web') else 'internet'
        started=self.t
        w.busy=True
        with patch.object(reach.sys,'platform','sunos5'),patch.object(reach,'servers',return_value=['192.0.2.9']), \
             patch.object(reach,'system',system),patch.object(reach,'route',return_value='other_route' if self.access=='vpn' else 'iwx'), \
             patch.object(reach,'command',self.run_os),patch.object(reach,'packets',return_value={}), \
             patch.object(reach,'resolve',return_value='8.8.8.8'),patch.object(reach,'secure',transport):
            r=reach.check(state)
        self.tick(.25)
        w.out.put((w.ticket,r,started,self.t))
        self.tick(delay)
        self.run()
        return r

class RC5(unittest.TestCase):
    def setup(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        gate=patch('reach.threading.Thread.start')
        gate.start()
        self.addCleanup(gate.stop)
        return Bench(d.name)

    def test_120_switches(self):
        b=self.setup()
        cases=['ok','arp','wan','web','nss','vpn','portal','ok','arp','ok']
        expect=dict(ok='internet',arp='gateway_down',wan='unreachable',web='partial',
                    nss='dns_down',vpn='other_route',portal='portal_possible')
        metrics={}
        labels=[A,B,C]
        for i,n in enumerate([B,C,A,C,B,A]*20):
            b.tick(125)
            prior=b.s
            k='ABC'[labels.index(prior['net'])]+'-'+'ABC'[labels.index(n)]
            before=len(b.steps)
            b.c.scan_time=b.t
            b.delay=(0,.35,1.3)[(i//6+i)%3]
            start=b.t
            b.run('join',n)
            self.assertEqual(b.events[-1][0],'ready',(i,b.steps[before:],b.s))
            self.assertEqual(b.steps[before:],['drop','wpa','cache','start','ACK'])
            self.assertNotEqual(prior['ack_id'],b.s['ack_id'])
            self.assertFalse(b.c.prefs['switch'])
            self.assertEqual(b.c.watch.status,'checking')
            b.access=case=cases[(i//6+i)%10]
            r=b.check()
            self.assertEqual(r['probe'],expect[case],(case,r))
            self.assertEqual(r['passed']+r['failed']+r['not_run'],4)
            self.assertNotIn('invalidate',b.steps[before:])
            ready=b.t-start-.25
            if case=='arp':
                self.assertEqual(r['first'],'internet')
                b.tick(3.1)
                self.assertEqual(b.check()['probe'],'gateway_down')
                self.assertEqual(b.steps[before:].count('invalidate'),1)
            else:
                b.tick(.4)
                self.assertEqual(b.check()['probe'],expect[case])
                self.assertEqual(len(b.steps)-before,5)
            if case=='arp':
                self.assertEqual(b.access,'ok')
            else:
                b.access='ok'  # simulated restoration of the external path
            self.assertEqual(b.check()['probe'],'internet')
            self.assertEqual(b.c.watch.status,'internet')
            self.assertEqual(n,b.s['net'])
            metrics.setdefault(k,[]).append((ready,b.t-start,case))
        self.assertEqual(len(metrics),6)
        for k,vals in sorted(metrics.items()):
            self.assertEqual(len(vals),20)
            self.assertEqual(set(x[2] for x in vals),set(cases))
            for j,label in enumerate(('ready','verified')):
                a=sorted(x[j] for x in vals)
                print('MODEL',k,label,'n=20 median=%.3f p95=%.3f max=%.3f'%(statistics.median(a),a[18],a[19]))
        self.assertEqual(len(b.ops('wpa')),120)
        self.assertEqual(len(b.ops('fresh')),120)
        self.assertEqual(b.steps.count('invalidate'),24)
        self.assertFalse(any(b.ops(a) for a in ('renew','radio_on','radio_off','open')))
        print('MODEL transitions=120 initial_web=36 unconfirmed=84 arp_actions=24 returned=120 end_fail=0')

    def test_watch_delivery(self):
        b=self.setup()
        b.check(10.8)
        row=next(v for k,v in b.logs if k=='probe')
        self.assertEqual(row['ms'],250)
        self.assertEqual(row['delivery_ms'],10800)
        self.assertEqual(b.c.watch.last,.25)

    def test_loss_with_switch_disabled(self):
        b=self.setup()
        b.c.scan_time=b.t
        b.run('join',C)
        b.check()
        b.s=port(None,2)
        b.aps=[row(D,'excellent'),row(B),row(A,'weak')]
        b.run()
        self.assertEqual(b.ops('wpa'),[C,B])
        self.assertFalse(b.ops('open'))
        self.assertEqual(b.check()['probe'],'internet')

    def test_two_assoc_waits(self):
        b=self.setup()
        b.c.last_radio=None
        b.s=port(None,1)
        b.failassoc=A
        b.aps=[row(A,'excellent'),row(B),row(D,'excellent')]
        b.run()
        self.assertGreaterEqual(b.t,14.917)
        self.assertLess(b.t,15.2)
        self.assertEqual(b.steps,['wpa'])
        self.assertTrue(b.c.fallback)
        self.assertIn(tuple(A),b.c.failed_assoc)
        b.tick(b.c.period)
        b.run()
        self.assertEqual(b.ops('wpa'),[A,B])
        self.assertEqual(len(b.ops('scan')),1)
        self.assertEqual(b.check()['probe'],'internet')
        print('ASSOC exhausted at %.3f, B dispatched at %.3f, no extra scan'%(b.t-.4,b.actions[[x[1] for x in b.actions].index('fresh')][0]))
        b.tick(30)
        b.s=port(None,3)
        b.c.last_radio=None
        b.c.scan_due=0
        b.run()
        self.assertEqual(b.ops('wpa')[-1],B)

    def test_bound_and_restart(self):
        b=self.setup()
        b.access='arp'
        b.stuck=True
        for _ in range(10):
            b.check()
            b.tick(31)
        self.assertEqual(b.steps,['invalidate'])
        c=b.new()
        c.prefs['refresh']=False
        for _ in range(5):
            b.check()
            b.tick(31)
        self.assertEqual(b.steps,['invalidate'])

    def test_renew_does_not_verify_web(self):
        b=self.setup()
        b.access='web'
        prev=b.s['ack_id']
        b.run('renew')
        self.assertNotEqual(prev,b.s['ack_id'])
        self.assertEqual(b.check()['probe'],'partial')
        self.assertEqual(b.steps,['renew'])

    def test_radio_cycle(self):
        b=self.setup()
        b.run('power_off')
        self.assertEqual(b.steps,['drop','radio_off'])
        b.run('power_on')
        self.assertEqual(b.steps[2:],['radio_on','wpa','cache','start','ACK'])
        self.assertEqual(b.check()['probe'],'internet')

if __name__=='__main__':
    unittest.main(verbosity=2)
