"""RC3 synthetic transitions through production Manager, helper, Watch and storage."""
from fixtures import Sim,A,B,C,D,E,ap,row,manager,storage
from test_rc2 import live
import tempfile,unittest
from unittest.mock import patch,Mock
import priv,reach,survey,telemetry

class Stability(unittest.TestCase):
    def test_interrupted_discovery_backoff(self):
        for visible in (False,True):
            s=self.setup_sim()
            s.c.visible=visible
            s.aps=[row(A),row(D)]
            s.s.update(parked=False,mlme=1,published=1)
            for i,delay in enumerate((3,6,12,24,24)):
                s.scan_rc=16 if i%2 else 0
                s.run()
                self.assertEqual(len(s.ops('scan')),i+1)
                self.assertFalse(s.muts())
                self.assertEqual(s.c.scan_due-s.t,delay)
                s.tick(delay-1)
                s.run()
                self.assertEqual(len(s.ops('scan')),i+1)
                s.tick(1)
            s.scan_rc=0
            s.s.update(parked=True,published=0)
            s.run()
            self.assertEqual(s.ops('wpa'),[A])
            self.assertEqual(s.c.empty_rounds,0)

    def setup_sim(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        s=Sim(d.name)
        s.c.settings.set('external',False)
        s.s=live(None,ip=False,route=False)
        def call(name,**kw):
            old=s.s.get('epoch',0)
            r=s.call(name,**kw)
            if name in ('radio_off','radio_on'):
                off=name=='radio_off'
                s.s=live(None,old,ip=False,route=False,running=False,
                         survey=dict(disabled=off,device_running=False))
            if name in ('wpa','open') and kw['net'] not in s.rejected:
                s.s=live(kw['net'],old+1,port_valid=True)
            return r
        s.c.call=call
        return s

    def test_on_is_not_loss(self):
        s=self.setup_sim()
        s.aps=[row(A),row(D)]
        for _ in range(25):
            s.run('power_on')
            self.assertEqual(s.events[-1][0],'ready')
            s.run('power_off')
        self.assertEqual(s.ops('wpa'),[A]*25)
        self.assertFalse(any(k=='lost' for k,v in s.logs))

    def test_intentional_switch_is_not_loss(self):
        s=self.setup_sim()
        s.run()
        s.c.aps=[row(A),row(B)]
        s.rejected=[B]
        initial=s.c.call
        def call(n,**kw):
            if n=='wpa':
                s.s=live(None,ip=False,route=False)
            return initial(n,**kw)
        s.c.call=call
        s.run('join',B)
        self.assertFalse(any(k=='lost' for k,v in s.logs))

    def test_real_loss_other_protected(self):
        s=self.setup_sim()
        s.aps=[row(A)]
        s.run()
        s.s=live(None,ip=False,route=False)
        s.aps=[row(D,'excellent'),row(B)]
        s.run()
        self.assertEqual(s.ops('wpa'),[A,B])
        self.assertEqual(sum(k=='lost' for k,v in s.logs),1)
        self.assertFalse(s.ops('open'))

    def test_driver_diag(self):
        value="146-3-0-0-5-3-2-1-123"
        a=survey.admission(lambda _:value)
        self.assertEqual(a['mgt_expired'],3)
        self.assertFalse(a['port_valid'])
        self.assertEqual(telemetry.clean(dict(event='sample',**a))['mlme'],3)
        for v in (value+'-1',value[:-3]+'4294967296',value.replace('-3-0','-3-1'),value[1:]):
            with self.assertRaises(ValueError):
                survey.admission(lambda _:v)

    def test_no_open_entry(self):
        s=self.setup_sim()
        s.c.connect(s.c.seq,s.s,D,auto=True)
        self.assertFalse(s.muts())
        with patch.object(priv,'snapshot',return_value=s.s):
            prop=Mock(return_value=0)
            for args in ({},{'auto':True},{'auto':0},{'auto':False,'pmk':'x'}):
                self.assertNotEqual(priv.perform('open',dict(net=D,**args),prop=prop)['rc'],0)
            prop.assert_not_called()
            self.assertEqual(priv.perform('open',dict(net=D,auto=False),prop=prop)['rc'],0)

    def test_mobile_profile(self):
        s=self.setup_sim()
        n=ap(90,A[0])
        s.aps=[dict(row(n),psk=True),row(D)]
        s.c.settings.profile(A,(False,9))
        s.run()
        self.assertFalse(s.ops('wpa'))
        self.assertEqual(s.events[-1][2]['owners'][tuple(n)],A)
        s.run('join',n)
        self.assertEqual(s.ops('wpa'),[n])
        self.assertNotIn(n[1],s.p.all())
        self.assertEqual(s.p.last(),A[1])
        self.assertEqual(s.c.settings.profile(A),(False,9))
        s.c.settings.profile(A,(True,9))
        s.run('power_off')
        s.run('power_on')
        self.assertEqual(s.ops('wpa'),[n,n])
        p=storage.Profiles(s.home)
        self.assertEqual(p.owners(s.aps,p.all())[tuple(n)],A)
        p.forget(A)
        self.assertFalse(p.owners(s.aps,p.all()))

    def test_incompatible_collision(self):
        for kind in ('none','unknown','wep','wpa'):
            s=self.setup_sim()
            n=ap(25,A[0],kind)
            s.aps=[dict(row(n),psk=kind!='wpa')]
            s.run()
            self.assertFalse(s.muts())
        s.p.save(ap(98,A[0]),'2'*64)
        s.aps=[dict(row(n),psk=True)]
        s.tick(45)
        s.run()
        self.assertFalse(s.muts())

    def test_profile_after_port_before_lease(self):
        for ok,ack in ((True,True),(True,False),(False,True)):
            s=self.setup_sim()
            s.aps=[row(E)]
            s.run('scan')
            def call(name,**kw):
                r=s.call(name,**kw)
                if name=='wpa':
                    s.s=live(E,epoch=4,port_valid=ok,ip=False,route=False,lease='SELECTING')
                    if not ack:
                        r['rc']=124
                return r
            s.c.call=call
            s.run('join',E,'fixture-only',True)
            self.assertEqual(s.events[-1][0],'dhcp_timeout' if ok else 'auth_timeout')
            self.assertEqual(E[1] in s.p.all(),ok and ack)
            if ok:
                self.assertEqual(s.c.late[1],not ack)
            else:
                self.assertIsNone(s.c.late)

    def test_manual_off_over_alias(self):
        s=self.setup_sim()
        s.p.manual(True)
        s.aps=[dict(row(ap(30,A[0])),psk=True)]
        for _ in range(10):
            s.run('power_off')
            s.run('power_on')
        self.assertFalse(s.ops('wpa'))
        self.assertTrue(s.p.manual())

    def test_open_never_automatic(self):
        for action in ('poll','power_on','resume','refresh','scan'):
            s=self.setup_sim()
            s.aps=[row(D),row(ap(25,A[0],'none'))]
            s.run(action)
            for _ in range(10):
                s.tick(100)
                s.run()
            self.assertFalse(s.muts())
            self.assertGreater(len(s.ops('scan')),1)
            s.run('scan')
            s.run('join',D)
            self.assertEqual(s.events[-1][0],'ready')
            s.s=live(None,epoch=2,route=False,ip=False)
            s.run()
            s.aps.append(row(A))
            s.tick(60)
            s.run()
            self.assertEqual(s.ops('wpa'),[A])
            self.assertEqual(s.ops('open'),[D])

    def test_no_open_switch(self):
        s=self.setup_sim()
        s.c.settings.set('external',True)
        s.c.settings.set('switch',True)
        s.aps=[row(D)]
        s.c.watch.tick=Mock()
        s.c.watch.prolonged=lambda:True
        s.c.discover=lambda g,a:(a,True)
        s.c.aps=s.aps
        s.c.stale=False
        s.c.scan_time=0
        s.c.source='umac'
        self.assertTrue(s.c.alternative(0,live(A)))
        self.assertFalse(s.muts())

    def test_browser_once(self):
        for stale in (False,True):
            s=self.setup_sim()
            s.aps=[row(D)]
            s.c.settings.set('external',True)
            w=s.c.watch
            w.tick=Mock()
            s.run('scan')
            s.run('join',D)
            self.assertTrue(s.c.portal_run)
            w.key=reach.identity(s.s)
            if stale:
                s.s.update(epoch=9)
            for result in ('portal_possible','portal','portal','internet','portal'):
                w.status=result
                s.c.publish(s.c.seq,'status',s.s)
            self.assertEqual(sum(bool(x.get('launch_portal')) for k,t,x in s.events),int(not stale))

    def test_captive_http(self):
        import io
        from contextlib import nullcontext
        for line,expected in [(b'200 OK\r\nContent-Type: text/html',1),
                 (b'302 Redirect\r\nLocation: https://example.invalid/',1),
                 (b'302 X\r\nLocation: file:///bogus',0),(b'511 X',2),
                 (b'302 X',0),(b'204 No Content',0),(b'503 X',0)]:
            sock=Mock()
            sock.recv.return_value=b'HTTP/1.1 '+line+b'\r\n\r\n'
            with patch('reach.resolve',return_value='192.0.2.2'),patch('reach.connect',return_value=nullcontext(sock)) as conn:
                self.assertEqual(reach.intercept(live(D),reach.HOSTS[0],[]),expected)
                self.assertEqual(conn.call_args.args[2],80)
                self.assertNotIn(b'Cookie',sock.sendall.call_args.args[0])

    def test_portal_confirm(self):
        for net,points,goal in ((A,[2],'portal_possible'),(D,[2],'portal'),
              (D,[0,1],'portal_possible'),(D,[1,1],'portal'),(D,[0,0],'portal_possible')):
            with patch('reach.sys.platform','sunos5'),patch('reach.servers',return_value=['192.0.2.1']),patch('reach.route',return_value='iwx'),patch('reach.command',return_value=(0,'')),patch('reach.system',return_value=None),patch('reach.one',return_value='portal_possible'),patch('reach.intercept',side_effect=points):
                self.assertEqual(reach.check(live(net,port_valid=True))['probe'],goal)

    def test_dns_mismatch_and_fallback(self):
        st=live(lease_dns=['192.0.2.50'],dns_match=False)
        with patch('reach.sys.platform','sunos5'),patch('reach.servers',return_value=['192.0.2.1']),patch('reach.route',return_value='iwx'),patch('reach.system',return_value=None),patch('reach.one',return_value='dns_down'),patch('reach.resolve',return_value='192.0.2.4') as dns,patch('reach.command',return_value=(0,'')):
            result=reach.check(st)
            self.assertTrue(result['lease_dns_ok'])
            self.assertEqual(result['probe'],'dns_down')
            self.assertEqual(dns.call_args.args[2],st['lease_dns'])
            self.assertNotIn('lease_dns',telemetry.flatten(st))

    def test_parked_end(self):
        for published in (0,1):
            s=self.setup_sim()
            s.s.update(parked=True,mlme=1,published=0)
            s.aps=[row(A)]
            s.rejected=[A]
            original=s.c.call
            def call(name,**kw):
                if name=='wpa':
                    s.s['published']=published
                return original(name,**kw)
            s.c.call=call
            s.run()
            self.assertEqual(s.ops('wpa'),[A])
            self.assertEqual(s.t>=16,bool(published))
            self.assertEqual(s.c.penalties[tuple(A)][1],s.t+4)

    def test_live_tree_not_fresh(self):
        s=self.setup_sim()
        s.s.update(parked=False,mlme=1,published=1)
        s.run()
        self.assertTrue(s.c.stale)
        self.assertFalse(s.ops('wpa'))

    def test_fast_confirmation(self):
        s=self.setup_sim()
        s.aps=[row(A)]
        s.run()
        self.assertEqual(s.events[-1][0],'ready')
        self.assertEqual(s.t,0)
        self.assertGreaterEqual(len(s.ops('status')),5)

if __name__=='__main__':
    unittest.main()
