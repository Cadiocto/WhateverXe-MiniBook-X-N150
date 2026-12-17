"""RC2. Synthetic networks and command boundaries, actual helper, store and worker."""
import unittest, tempfile, json
from unittest.mock import patch, Mock
from fixtures import *
import reach, priv, survey

def live(net=A,epoch=1,**kw):
    d=state(net,True,epoch=epoch,started_ns=epoch*100,onlink=True,ack_match=True,dhcp_sent=2,
            dhcp_recv=1,rcs={'dhcp':0},survey={'disabled':False,'device_running':True})
    d.update(kw)
    return d

class RC2(unittest.TestCase):
    def test_generic_route_warning(self):
        prefix='Dec 17 20:00:01 host in.routed[1]: '
        line=prefix+'route 192.0.2.0 --> 192.0.2.20 nexthop is not directly connected'
        event=telemetry.parse_kernel(line)
        self.assertEqual(event,dict(phase='route_context',stamp=line[:15]))
        self.assertEqual(telemetry.clean(dict(event='kernel',**event))['phase'],'route_context')
        self.assertFalse(telemetry.parse_kernel(line.replace('in.routed','unknown')))
        self.assertFalse(telemetry.parse_kernel(prefix+'route ok'))
    def test_boot_stages(self):
        rows=[dict(origin='system',event='start',mono=23,utc=110),
              dict(origin='tray',event='start',mono=25,utc=112),
              dict(origin='tray',event='associated',mono=30,utc=117),
              dict(origin='tray',event='ready',mono=35,utc=122),
              dict(origin='tray',event='probe',probe='internet',mono=36,utc=123),
              dict(origin='tray',event='start',mono=37,utc=124)]
        stamps=telemetry.observations(rows,100)
        self.assertEqual(stamps['smf_monitor'],[23,10])
        self.assertEqual(stamps['tray'],[25,12])
        self.assertEqual(stamps['local_ready'],[35,22])
        self.assertEqual(stamps['https_204'],[36,23])
        self.assertNotIn('driver',stamps)
        self.assertEqual(telemetry.observations([],0),{})
    def test_consumed_before_stat(self):
        for exists in (False,True):
            with tempfile.TemporaryDirectory() as d:
                a=desktop.Instance(Path(d))
                self.addCleanup(a.release)
                if exists:
                    a.request.touch(mode=0o600)
                real=os.fstat
                def consume(fd):
                    a.request.unlink()
                    return real(fd)
                with patch('desktop.fcntl.lockf',side_effect=BlockingIOError),patch('os.fstat',consume):
                    self.assertIs(a.start(True,.1),False)
    def test_unsafe_marker(self):
        with tempfile.TemporaryDirectory() as d:
            a=desktop.Instance(Path(d))
            self.addCleanup(a.release)
            a.request.write_text('')
            a.request.chmod(0o600)
            os.link(a.request,Path(d)/'hard')
            with patch('desktop.fcntl.lockf',side_effect=BlockingIOError):
                with self.assertRaises(PermissionError):
                    a.start(True,.1)
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        sim=self.sim=Sim(td.name)
        sim.s=live()
        c=self.c=sim.c
        c.settings.set('external',False)
        c.aps=sim.aps
        c.scan_time=0
        c.stale=False
        self.response=0
        self.after=live(B,2)
        def call(n,**kw):
            r=sim.call(n,**kw)
            if n=='wpa':
                sim.s=live(kw['net'],getattr(self,'forced',1+len(sim.ops('wpa'))),lease_id='new-times-only',lease='INIT_REBOOT')
            if n=='fresh':
                self.assertEqual(kw['generation'],[sim.s['epoch'],sim.s['started_ns']])
                sim.s=self.after
                r['rc']=self.response
            return r
        c.call=call
    def read(self):
        return manager.ready(self.c.sample(self.c.seq))
    def test_false_bound_after_different_tag(self):
        self.response=124
        self.after.update(lease_id='new-stale')
        self.sim.run('join',B)
        self.assertNotIn('ready',[k for k,s,e in self.sim.events])
        self.assertFalse(self.read())
        self.c=self.sim.new()
        self.assertFalse(self.read())
    def test_old_ack_tag_on_legacy_refresh(self):
        # The old controller can issue EXTEND during INIT_REBOOT and
        # accept changed dates even if it timed out. No new ACK is injected.
        old=self.c.call
        def agent(action,**kw):
            r=old(action,**kw)
            if action in ('fresh','renew'):
                self.sim.s=live(B,2,lease_id='different-dates',dhcp_recv=0)
                return dict(rc=124)
            return r
        self.c.call=agent
        self.sim.run('join',B)
        self.assertNotIn('ready',[k for k,s,e in self.sim.events])
        self.assertFalse(self.read())

    def test_dns_five_then_opt_in(self):
        self.sim.run('join',B)
        self.sim.t=150
        self.c.settings.set('external',True)
        s=self.sim.s
        w=self.c.watch
        w.reset(reach.identity(s))
        w.due=200
        w.status=w.error_kind='dns_down'
        w.first,w.last,w.failures=10,150,5
        self.c.scan_due=300
        self.assertFalse(self.c.alternative(0,s))
        self.c.settings.set('switch',True)
        self.after=live(A,3)
        usual=self.c.call
        def call(name,**kw):
            r=usual(name,**kw)
            if name=='scan':
                r.update(source='umac')
            return r
        self.c.call=call
        with patch.object(w,'probe',return_value=dict(probe='unknown')):
            self.assertTrue(self.c.alternative(0,s))
            self.assertEqual(self.sim.muts(),['wpa','fresh','wpa','fresh'])
            self.assertGreater(self.c.switch_due,self.sim.t+1700)

    def test_cancelled_helper_not_trusted(self):
        old=self.c.call
        def interrupt(action,**kw):
            r=old(action,**kw)
            if action=='fresh':
                self.c.seq+=1
            return r
        self.c.call=interrupt
        with self.assertRaises(controller.Cancelled):
            self.sim.run('join',B)
        self.c=self.sim.new()
        self.assertFalse(self.read())

    def test_equal_private_subnet(self):
        self.sim.run('join',B)
        self.assertTrue(self.read())
        self.assertEqual(self.sim.muts(),['wpa','fresh'])
        self.assertLess(self.sim.t,1)
        self.c=self.sim.new()
        self.assertTrue(self.read())
        self.sim.s.update(lease='RENEWING',dhcp_recv=0)
        self.assertTrue(self.read())
    def test_mobile_and_return(self):
        self.after.update(address='198.51.100.40',gateway='198.51.100.1')
        self.sim.run('join',B)
        self.assertTrue(self.read())
        self.sim.s=live(A,3)
        self.assertFalse(self.read())
        self.after=self.sim.s.copy()
        self.c.restart(0,self.sim.s)
        self.assertTrue(self.read())
    def test_no_offer_nak_then_late_ack(self):
        self.after.update(lease='SELECTING',ip=False,route=False,dhcp_recv=0)
        self.sim.run('join',B)
        self.assertFalse(self.read())
        for phase in ('REQUESTING','SELECTING','PRE_BOUND','BOUND'):
            self.sim.s=live(B,2,lease=phase,dhcp_recv=0)
            self.assertFalse(self.read())
        self.sim.s['dhcp_recv']=1
        self.sim.run()
        self.assertTrue(self.read())
        self.assertEqual(self.sim.muts(),['wpa','fresh'])
    def test_late_old_epoch(self):
        self.sim.run('join',B)
        self.sim.s=live(B,3)
        self.assertFalse(self.read())
        self.sim.s=live(B,2)
        self.assertFalse(self.read())
    def test_lost_reply_to_start(self):
        self.after.update(lease='INIT_REBOOT')
        self.sim.run('join',B)
        self.sim.s=live(B,2)
        self.assertFalse(self.read())
    def test_route_and_renew(self):
        self.sim.run('join',B)
        self.sim.s.update(onlink=False)
        self.assertFalse(self.read())
        self.sim.s.update(onlink=True)
        self.assertTrue(self.read())
        self.sim.s.update(lease='INIT_REBOOT')
        self.assertFalse(self.read())
        self.sim.s.update(lease='BOUND',lease_id='changed')
        self.assertFalse(self.read())
    def test_roam_same_epoch(self):
        self.sim.run('join',B)
        self.sim.s.update(net=ap(25,B[0]))
        self.assertTrue(self.read())
        self.assertEqual(len(self.sim.ops('fresh')),1)
    def test_epoch_churn(self):
        for i in range(1,151):
            s=self.sim.s=live(B,i)
            self.assertFalse(self.read())
            self.after=live(B,i)
            self.c.restart(0,s)
            self.assertTrue(self.read())
        self.assertNotIn(B[0],self.c.guard_path.read_text())
    def test_lost_while_addressing_then_recover(self):
        self.after=live(None,2,ip=False,route=False)
        self.sim.run('join',B)
        self.assertNotEqual(self.sim.events[-1][0],'ready')
        self.after=live(A,3)
        self.sim.run()
        self.assertEqual(self.sim.ops('wpa'),[B,A])
        self.assertFalse(self.c.prefs['switch'])
        self.assertTrue(self.read())
    def test_old_run_cannot_authorize_new_wpa(self):
        self.forced=1
        self.sim.run("join",B)
        self.assertNotIn("ready",[k for k,s,e in self.sim.events])
        self.assertEqual(self.sim.muts(),["wpa"])
    def test_loss_respects_manual(self):
        self.sim.run('join',B)
        self.sim.p.manual(True)
        self.sim.s=live(None,2)
        self.sim.run()
        self.assertEqual(self.sim.ops('wpa'),[B])
    def test_loss_no_saved(self):
        self.sim.run('join',B)
        self.sim.s=live(None,2)
        self.sim.aps=[row(E)]
        self.sim.run()
        self.assertEqual(self.sim.ops('wpa'),[B])
        self.assertIn(B[1],self.sim.p.all())
        self.sim.tick(15)
        self.sim.aps=[row(A)]
        self.after=live(A,3)
        self.sim.run()
        self.assertEqual(self.sim.ops('wpa'),[B,A])
    def test_pause_no_pin(self):
        self.sim.run('join',B)
        self.c.join_pause='failed'
        self.c.blocked=True
        self.sim.s=live(None,2)
        self.after=live(A,3)
        self.sim.run()
        self.assertEqual(self.sim.ops('wpa'),[B,A])
    def test_dns_evidence(self):
        w=reach.Watch(lambda:self.sim.t)
        s=self.sim.s
        w.reset(reach.identity(s))
        for i in range(5):
            self.sim.t=i*31
            w.out.put((w.ticket,dict(probe='dns_down',count=2,first='dns_down',last='dns_down'),self.sim.t))
            w.tick(s,True,Mock())
            self.assertEqual(w.prolonged(),i==4)
        w.reset(reach.identity(dict(s,dns_id='different')))
        self.assertFalse(w.prolonged())
    def test_dns_stale_worker(self):
        s=self.sim.s
        for changes in (dict(epoch=3),dict(dns_id='second'),dict(started_ns=777)):
            w=reach.Watch(lambda:1,lambda s:dict(probe='unknown'))
            w.reset(reach.identity(s))
            w.out.put((w.ticket,dict(probe='internet'),0))
            w.tick(dict(s,**changes),True,Mock())
            self.assertNotEqual(w.status,'internet')
    def test_helper_exclusive(self):
        s=live(B,2,lease='INIT_REBOOT')
        data=dict(generation=[2,200],net=B)
        empty=live(B,2,ip=False,route=False,rcs={'dhcp':2})
        for after in [dict(empty,epoch=3),dict(empty,route=True),dict(empty,managed=True),
                      dict(empty,rcs={'dhcp':124}),dict(empty,net=A),empty]:
            runner=Mock(return_value=(0,''))
            with patch.object(priv,'snapshot',side_effect=[s,after]),patch.object(priv,'discard_cache') as clear:
                r=priv.perform('fresh',data,runner)
                self.assertEqual(r['rc']==0,after==empty)
                self.assertEqual(clear.called,after==empty)
                cmds=[v[0][0] for v in runner.call_args_list]
                self.assertEqual(cmds[0],priv.IFC+['drop','wait','4'])
                self.assertEqual(len(cmds),1+int(after==empty))
                if after==empty:
                    self.assertEqual(cmds[1],priv.IFC+['start','wait','0'])
    def test_drop_timeout(self):
        with patch.object(priv,'snapshot',return_value=live()),patch.object(priv,'discard_cache') as clear:
            run=Mock(return_value=(124,''))
            self.assertEqual(priv.perform('fresh',dict(generation=[1,100],net=A),run)['rc'],124)
            clear.assert_not_called()
            self.assertEqual(run.call_count,1)
    def test_guard_during_renew(self):
        with patch.object(priv,'snapshot',return_value=live(lease='INIT_REBOOT')):
            run=Mock()
            self.assertTrue(priv.perform('renew',dict(generation=[1,100],net=A),run)['rc'])
            run.assert_not_called()
    def test_stop_does_not_depend_on_drop(self):
        with patch.object(priv,'snapshot',return_value=live()):
            prop=Mock(return_value=0)
            r=priv.perform('radio_off',{},Mock(return_value=(2,'')),prop)
            self.assertEqual((r['rc'],r['drop_rc']),(0,2))
            prop.assert_called_once_with(b'_ax217_action',b'v1-off')
    def test_cache_scope(self):
        for m,u,n in ((0o100600,0,1),(0o120777,0,1),(0o100666,0,1),(0o100600,7,1),(0o100600,0,2)):
            with patch('priv.os.lstat',side_effect=[Mock(st_mode=0o40755,st_uid=0),
                    Mock(st_mode=m,st_uid=u,st_nlink=n)]),patch('priv.os.unlink') as unlink:
                if (m,u,n)==(0o100600,0,1):
                    priv.discard_cache()
                    unlink.assert_called_once_with('/etc/dhcp/iwx0.dhc')
                else:
                    self.assertRaises(PermissionError,priv.discard_cache)
                    unlink.assert_not_called()
    def test_health(self):
        self.assertEqual(survey.health(lambda n:'145-1-0-0-0-0-0-0-3-1-0-30')['uid'],3)
        for x in ('145-1','145-1-0-0-0-0-0-0-4-1-0-0','144-1-0-0-0-0-0-0-0-1-0-1'):
            self.assertRaises(ValueError,survey.health,lambda n:x)
    def test_status_fields(self):
        s=axio.decode('', 'iwx0/v4:dhcp:ok:192.0.2.18/24','iwx0 BOUND 2 1 0 [PRIMARY]',
            'default 198.51.100.1 UG 1 0 iwx0','disabled')
        self.assertTrue(s['primary'] and s['dhcp_recv']==1 and not s['onlink'])
    def test_primary_not_inherited(self):
        # A previous primary indication is not a reservation on other PIFs.
        s=live(A,1,primary=True)
        a=live(A,1,ip=False,route=False,rcs={'dhcp':2})
        run=Mock(return_value=(0,''))
        with patch.object(priv,'snapshot',side_effect=[s,a]),patch.object(priv,'discard_cache'):
            r=priv.perform('fresh',dict(generation=[1,100],net=A),run)
        self.assertFalse(r['rc'])
        self.assertEqual(run.call_args_list[-1][0][0],priv.IFC+['start','wait','0'])

    def test_same_prefix_wrong_router(self):
        self.after.update(ack_match=False,gateway='192.0.2.9')
        self.sim.run('join',B)
        self.assertFalse(self.read())

    def test_epoch_swap_during_late(self):
        self.after.update(ip=False,route=False,lease='REQUESTING')
        self.sim.run('join',B)
        self.assertIsNotNone(self.c.late)
        self.sim.s=live(B,3)
        self.c.sample(0)
        self.assertIsNone(self.c.late)

    def test_read_live_ack(self):
        for addr,route,other,ok in (('192.0.2.18','192.0.2.1',False,True),
                ('192.0.2.18','192.0.2.7',False,False),
                ('192.0.2.19','192.0.2.1',False,False),
                ('192.0.2.18','192.0.2.1',True,False)):
            data=iter(['910238',addr,route,'','192.0.2.11','910237' if other else '910238'])
            def run(args,t):
                self.assertEqual(args[:3],['/sbin/dhcpinfo','-i','iwx0'])
                return 0,next(data)
            r=priv.ack_fields(live(),run,['192.0.2.22'])
            self.assertEqual(r['ack_match'],ok)
            self.assertNotIn('910238',json.dumps(r))
            if ok:
                self.assertFalse(r['dns_match'])
                self.assertTrue(r['dns_supplied'])
        r=priv.ack_fields(live(),lambda *args:(124,''),[])
        self.assertEqual(r,dict(ack_match=False,ack_rc=124))

    def test_dns_change_before_probe(self):
        with patch.object(sys,'platform','sunos5'),patch('reach.servers',return_value=['192.0.2.11']),patch('reach.one') as one:
            self.assertEqual(reach.check(live(dns_id='previous'))['probe'],'unknown')
            one.assert_not_called()

    def test_classless_router_priority(self):
        for route,gateway,ok in (('0.0.0.0/0:192.0.2.9','192.0.2.9',True),
              ('0.0.0.0/0:192.0.2.9','192.0.2.1',False),
              ('203.0.113.0/24:192.0.2.7','192.0.2.1',False),
              ('bad','192.0.2.1',False)):
            data=dict(Xid='4294967295',Yiaddr='192.0.2.18',Router='192.0.2.1',
                      ClasslessRoute=route,DNSserv='192.0.2.3')
            r=priv.ack_fields(live(gateway=gateway),lambda a,t:(0,data[a[-1]]),[])
            self.assertEqual(r['ack_match'],ok)
    def test_multiple_gateways(self):
        info=dict(Xid='1',Yiaddr='192.0.2.18',Router='192.0.2.1 192.0.2.2',
                  ClasslessRoute='',DNSserv='')
        for g,ok in (('192.0.2.2',True),('192.0.2.9',False)):
            r=priv.ack_fields(live(gateways=['192.0.2.1',g]),lambda a,t:(0,info[a[-1]]),[])
            self.assertEqual(r['ack_match'],ok)
    def test_stats_sources(self):
        s=telemetry.health(lambda *x:(0,'link:0:iwx0:ierrors 9\niwx:0:mac:ierrors 4'))
        self.assertEqual((s['iwx_ierrors'],s['link_ierrors'],s['ierrors']),(4,9,9))
if __name__=='__main__':
    unittest.main(verbosity=2)
