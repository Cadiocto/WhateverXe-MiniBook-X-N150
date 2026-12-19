"""RC5 offline replay. Real decisions, synthetic clock and I/O. Never contact an AP."""
import errno, json, statistics, struct, tempfile, unittest
from unittest.mock import patch, Mock
from fixtures import Sim, A, B, C, D, row, manager, storage, telemetry
from test_rc2 import live
import priv, reach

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
        self.ack_at=None
        self.delay=0
        self.access='ok'
        self.scan_time=0
        self.refuse=False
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
        b.new()
        self.assertIn(tuple(A),b.c.failed_assoc)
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

    def test_change_during_repair(self):
        for k,v in (('ack_id','new'),('net',B),('route_id','other'),('address','192.0.2.5'),
                    ('offered_dns_id','new'),('dns_id','new'),('fw_faults',2),('stops',2),
                    ('port_valid',False),('epoch',2),('started_ns',151),('primary',True),
                    ('resolver_id','new'),('survey',dict(disabled=True)),('managed',True),
                    ('published',1),('fw_file','replaced')):
            with self.subTest(field=k):
                b=self.setup()
                b.access='arp'
                b.check()
                b.tick()
                b.hook=lambda:b.s.update({k:v})
                b.check()
                self.assertEqual(len(b.ops('repair')),1)
                self.assertFalse(b.steps)
                self.assertIn('refused',[v.get('phase') for event,v in b.logs if event=='repair'])

    def test_deny_policy_move_and_freshness(self):
        for mode in ('auto_profile','external','manual','forgotten','pending','old','changed','disabled','switch'):
            b=self.setup()
            b.access='arp'
            b.check()
            b.tick()
            m=b.c
            if mode=='auto_profile': m.settings.profile(A,(False,0))
            if mode=='manual': b.p.manual(True)
            if mode=='forgotten': b.p.forget(A)
            if mode=='pending': m.pending=('leave',())
            if mode=='external': m.prefs['external']=False
            if mode=='disabled': m.prefs['enabled']=False
            if mode=='changed': m.revision+=1
            if mode=='switch': m.prefs['switch']=True
            if mode=='old': b.tick(45)
            if mode in ('disabled','external'):
                m.repair_path(m.seq,b.s)
            else:
                b.check()
            self.assertEqual(b.steps,['invalidate'] if mode=='switch' else [],mode)

    def test_cancelled_helper(self):
        b=self.setup()
        s=b.s
        data=dict(net=A,generation=priv.generation(s),proof=priv.probe_key(s))
        with patch.object(priv,'snapshot',b.now),patch.object(priv,'invalidate_incomplete') as mutate:
            self.assertEqual(priv.perform('repair',data,b.run_os,cancelled=lambda:True)['rc'],16)
            mutate.assert_not_called()

    def test_unresolved_only(self):
        for flags,accepted in [('U',True),('SU',False),('Ud',False),('PU',False),
                  ('Uo',False),('D',False),('A',False),('00:11:22:33:44:55',False)]:
            line='iwx0 192.0.2.1 255.255.255.255 '+flags
            self.assertEqual(reach.neighbour('192.0.2.1',lambda *_:(0,line))=='incomplete',accepted)
            self.assertEqual(reach.neighbour('192.0.2.1',lambda *_:(0,line+'\n'+line)),'ambiguous')
            self.assertEqual(reach.neighbour('192.0.2.1',lambda *_:(0,line.replace('iwx0','tun0'))),'absent')

    def test_ioctl_layout_and_reread(self):
        import socket, types
        for reason in ('ok','other','index','permanent','static','moved','cancel','mac','publish','form'):
            calls=[]
            def ctl(fd,number,buf,mutate):
                self.assertEqual(len(buf),512)
                self.assertEqual(buf[:8],bytes.fromhex('02000000c0000201'))
                self.assertEqual(buf[256:268],bytes.fromhex('190000000004000069777830'))
                self.assertTrue(mutate)
                calls.append(number)
                if number==0xc00069a7:
                    flags={'permanent':5,'publish':9,'static':33}.get(reason,1)
                    struct.pack_into('=I',buf,508,flags)
                    struct.pack_into('=H',buf,258,5 if reason=='index' else 4)
                    buf[262]=5 if reason=='form' else 6
                    if reason=='other':buf[264:268]=b'tun0'
                    if reason=='mac' or (reason=='moved' and len(calls)>1):
                        buf[268]=2
                else:
                    self.assertEqual(number,0x800069a8)
                    self.assertEqual(reason,'ok')
            with patch('priv.sys.platform','sunos5'),patch('priv.os.uname',return_value=types.SimpleNamespace(version='illumos-c893fd03ad')), \
                    patch.object(socket,'if_nametoindex',return_value=4),patch.object(socket,'socket'), \
                    patch('priv.fcntl.ioctl',ctl):
                self.assertEqual(priv.invalidate_incomplete('192.0.2.1',lambda:reason!='cancel'),0 if reason=='ok' else 16)
                self.assertEqual(calls.count(0x800069a8),int(reason=='ok'))
                if reason=='ok':
                    self.assertEqual(calls[:2],[0xc00069a7]*2)

    def test_no_late_proof(self):
        for field in ('net','epoch','started_ns','gateway','gateways','address','route_id',
                      'lease_id','ack_id','dns_id','resolver_id','offered_dns_id','port_valid',
                      'firmware','fw_version','fw_faults','stops','primary','fw_hold','fw_file','fw'):
            b=self.setup()
            w=b.c.watch
            w.reset(reach.identity(b.s))
            w.busy=True
            w.out.put((w.ticket,dict(probe='internet'),0,1))
            newer=dict(b.s,**{field:B if field=='net' else 'new'})
            b.tick(2)
            w.tick(newer,True,Mock())
            self.assertEqual(w.status,'checking',field)
            self.assertIsNone(w.last)

    def test_controller_rechecks_before_wpa(self):
        b=self.setup()
        fn=b.c.call
        def intervening(name,**data):
            r=fn(name,**data)
            if name=='drain':
                b.s=port(C,5)
            return r
        b.c.call=intervening
        b.run('join',B)
        self.assertEqual(b.steps,['drop'])
        self.assertEqual(b.s['net'],C)
        self.assertNotEqual(b.events[-1][0],'ready')

    def test_hung_old_agent(self):
        b=self.setup()
        run=b.run_os
        def timeout(cmd,seconds):
            if 'drop' in cmd:return 124,''
            return run(cmd,seconds)
        b.run_os=timeout
        b.run('join',B)
        self.assertFalse(b.steps)
        self.assertFalse(b.ops('wpa'))
        self.assertEqual(b.s['net'],A)
        self.assertEqual(b.events[-1][0],'rescan')

    def test_duplicate_static_dhcp_and_foreign(self):
        import axio
        for addr in ('iwx0/v4:dhcp:duplicate:192.0.2.9/24','iwx0/v4:static:ok:192.0.2.9/24',
                     'iwx0/v4:dhcp:ok:192.0.2.9/24\niwx0/mine:static:ok:192.0.2.10/24'):
            s=axio.decode('iwx0:disconnected:::::',addr,'','','disabled','0-0-0-0')
            self.assertFalse(manager.safe(s))
        b=self.setup()
        for field,val in [('managed',True),('ack_match',False),('checking_radio',1),('tentative',True),('lease','INIT_REBOOT')]:
            s=dict(b.s,**{field:val})
            run=Mock()
            with patch('priv.snapshot',return_value=s):
                result=priv.perform('drain',dict(net=A,generation=priv.generation(s),proof=priv.probe_key(s)),run)
            self.assertNotEqual(result['rc'],0)
            run.assert_not_called()

    def test_classless_xid_and_primary(self):
        s=port(A,2)
        for option,match in (('0.0.0.0/0:192.0.2.1',True),('10.0.0.0/8:192.0.2.1',False),
                             ('0.0.0.0/0:192.0.2.254',False)):
            data=dict(Yiaddr=s['address'],Router='192.0.2.254',ClasslessRoute=option,DNSserv='192.0.2.3')
            for xids in ([7,7],[7,8]):
                x=iter(xids)
                def run(cmd,timeout):
                    self.assertEqual(cmd[:3],['/sbin/dhcpinfo','-i','iwx0'])
                    return 0,str(next(x)) if cmd[-1]=='Xid' else data[cmd[-1]]
                r=priv.ack_fields(s,run,['192.0.2.99'])
                self.assertEqual(r['ack_match'],match and xids[0]==xids[1])

    def test_report_no_private_fields(self):
        b=self.setup()
        b.check()
        j=telemetry.Journal(b.home/'journal',boot=('a'*12,100))
        for event,kw in b.logs:
            j(event,password='NEVER-SAVE',payload='NEVER-SAVE',**kw)
        data=(j.dir/'events').read_text()
        for raw in ('NEVER-SAVE',A[1],A[0],json.dumps(A[0]),b.s['gateway'],b.s['address'],'1'*64,reach.WEB):
            self.assertNotIn(raw,data)
        recorded=[json.loads(line) for line in data.splitlines()]
        v,=[r for r in recorded if r['event']=='probe']
        self.assertEqual((v['attempted'],v['passed'],v['failed'],v['probe_skipped']),(3,2,1,1))
        self.assertEqual(v['delivery_ms'],0)
        self.assertEqual(v['backup_web'],'skipped')

    def test_report_opt_out(self):
        b=self.setup()
        self.assertTrue(telemetry.allow_probe(b.home))
        b.c.settings.set('external',False)
        self.assertFalse(telemetry.allow_probe(b.home))
        b.c.settings.set('external',True)
        b.c.settings.set('enabled',False)
        self.assertFalse(telemetry.allow_probe(b.home))
        b.c.settings.set('enabled',True)
        storage.arm(storage.hold_path(b.p.new,'external'))
        self.assertFalse(telemetry.allow_probe(b.home))

    def test_transient_ready_does_not_refill(self):
        b=self.setup()
        b.c.sample(0)
        b.c.repairs=2
        b.c.healthy(b.s)
        self.assertEqual(b.c.repairs,2)
        b.s=port(A,5)
        b.c.sample(0)
        self.assertEqual(b.c.repairs,0)

    def test_bad_address_attribution(self):
        for text,kind in [('iwx0','iwx'),('dhcpagent: iwx0','dhcpagent'),('iwm','iwm')]:
            data=telemetry.parse_kernel('Dec 18 08:42:00 h '+text+' bad address errno 7')
            self.assertEqual((data['subsystem'],data['errno']),(kind,7))

    def test_resolver_scope(self):
        from unittest.mock import mock_open
        for second in ('::1','2001:db8::1','127.0.0.1','bad'):
            with patch('builtins.open',mock_open(read_data=('nameserver 192.0.2.1\nnameserver '+second).encode())):
                self.assertFalse(reach.servers())

    def test_counter_reset(self):
        first={'ipackets':('a',100),'ierrors':('b',70),'oerrors':('c',1)}
        after={'ipackets':('a',105),'ierrors':('b',1),'oerrors':('d',2)}
        self.assertEqual(reach.deltas(first,after),{'delta_ipackets':5})

    def test_expired_budget(self):
        b=self.setup()
        with patch('reach.sys.platform','sunos5'),patch('reach.servers',return_value=['192.0.2.1']), \
             patch('reach.time.monotonic',side_effect=[1,30]),patch('reach.packets',return_value={}), \
             patch('reach.connect') as send:
            r=reach.check(b.s)
            self.assertEqual((r['reason'],r['probe_skipped']),('timeout',4))
            send.assert_not_called()

    def test_elapsed_queued_and_bad_worker(self):
        b=self.setup()
        w=b.c.watch
        for stop in (91,500):
            w.reset(reach.identity(b.s))
            w.busy=True
            w.out.put((w.ticket,dict(probe='internet'),0,.1))
            b.t=stop
            w.tick(b.s,True,Mock())
            self.assertNotEqual(w.status,'internet')
            self.assertIsNone(w.last)

    def test_real_thread_during_scan(self):
        import threading
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        b=Bench(d.name)
        m=b.c
        m.prefs['refresh']=True
        m.scan_due=0
        m.watch.reset(reach.identity(b.s))
        m.watch.due=1000
        wait=threading.Event()
        end=threading.Event()
        launched=threading.Event()
        worker=m.call
        def call(name,**kw):
            if name=='scan':
                wait.set()
                if not end.wait(3):raise AssertionError('scan timeout')
            return worker(name,**kw)
        def probe(s):
            launched.set()
            return dict(probe='internet')
        m.call=call
        m.watch.probe=probe
        m.pause=None
        m.thread.start()
        try:
            self.assertTrue(wait.wait(3))
            self.assertTrue(m.submit('check'))
            self.assertEqual(m.pending,('check',()))
            m.prefs['refresh']=False
            end.set()
            self.assertTrue(launched.wait(3))
            self.assertTrue(any(event=='cancelled' for event,_ in b.logs))
        finally:
            end.set()
            m.close()
            m.thread.join(4)
        self.assertFalse(m.thread.is_alive())

    def test_scheduled_arp_recovery(self):
        # No writes to Watch's queue or status. Run the normal production
        # polling loop with a real worker and an accelerated clock.
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        b=Bench(d.name)
        b.access='arp'
        m=b.c
        w=m.watch
        def transport(s,h,ip):
            if h in reach.HOSTS:
                return 'internet' if h==reach.HOSTS[0] else 'unknown'
            return 'unreachable' if b.access=='arp' else 'internet'
        def collect():
            with w.out.not_empty:
                self.assertTrue(w.out.not_empty.wait_for(lambda:w.out._qsize()>0,3))
            b.run()
        with patch.object(reach.sys,'platform','sunos5'),patch.object(reach,'servers',return_value=['192.0.2.9']), \
             patch.object(reach,'system',return_value='8.8.8.8'),patch.object(reach,'route',return_value='iwx'), \
             patch.object(reach,'command',b.run_os),patch.object(reach,'packets',return_value={}), \
             patch.object(reach,'resolve',return_value='8.8.8.8'),patch.object(reach,'secure',transport):
            b.run()
            collect()
            self.assertEqual(w.status,'gateway_down')
            self.assertEqual(w.due,3)
            b.tick(2.9)
            b.run()
            self.assertFalse(w.busy)
            b.tick(.2)
            b.run()
            collect()
            self.assertEqual(b.steps,['invalidate'])
            b.tick(.3)
            b.run()
            collect()
            self.assertEqual(w.status,'internet')
            self.assertEqual([v['phase'] for k,v in b.logs if k=='repair'],
                             ['recheck','arp','issued','repaired'])
            self.assertEqual(len([v for k,v in b.logs if k=='probe']),3)
        m.close()

    def test_secondary_dns_error_is_not_primary(self):
        b=self.setup()
        b.s.update(lease_dns=['192.0.2.254'])
        with patch('reach.sys.platform','sunos5'),patch('reach.servers',return_value=['192.0.2.1']), \
             patch('reach.packets',return_value={}),patch('reach.one',return_value='dns_down'), \
             patch('reach.system',return_value=None),patch('reach.route',return_value='iwx'), \
             patch('reach.command',return_value=(0,'')),patch('reach.connect',side_effect=TimeoutError()):
            r=reach.check(b.s)
        self.assertEqual(r['probe'],'dns_down')
        self.assertFalse(r['lease_dns_ok'])
        self.assertEqual(r['lease_dns_error'],'timeout')
        self.assertEqual(r['primary_web_error'],'nss')

    def test_new_attempt_replaces_old_success(self):
        b=self.setup()
        b.check()
        w=b.c.watch
        old=w.ticket
        w.request(b.s)
        self.assertEqual(w.details,{})
        self.assertEqual(w.status,'checking')
        w.out.put((old,dict(probe='internet'),0,b.t))
        w.tick(b.s,True,Mock())
        self.assertIsNone(w.last)

if __name__=='__main__':
    unittest.main(verbosity=2)
