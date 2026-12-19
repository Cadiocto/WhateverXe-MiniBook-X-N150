"""Supersede accepted DHCP on a real serial manager with simulated OS boundaries."""
import json,os,tempfile,threading,unittest,time
from unittest.mock import patch,Mock
from test_rc5 import A,B,C,D,Bench,empty,port,row,manager
from test_tl54 import Survey
from fixtures import ap
import axio,controller,priv,storage,telemetry

class Pending(Survey):
    def run_os(self,cmd,seconds):
        result=super().run_os(cmd,seconds)
        if cmd==priv.IFC+['drop','wait','4'] and getattr(self,'clear_tentative',True):
            self.s['tentative']=False
        if cmd==priv.IFC+['start','wait','0']:
            self.s.update(dhcp_sent=1,dhcp_recv=0,dhcp_bad=0)
        return result

def fresh_list(b):
    b.c.scan_time=b.t
    b.c.source='umac'
    b.c.aps=b.aps
    b.c.stale=False

class Replace(unittest.TestCase):
    def make(self,start=True,worker=False):
        h=tempfile.TemporaryDirectory()
        self.addCleanup(h.cleanup)
        if not worker:
            gate=patch('reach.threading.Thread.start')
            gate.start()
            self.addCleanup(gate.stop)
        b=Pending(h.name)
        b.c.boot='d'*12
        b.c.record(0,b.s,True,True)
        b.c.settings.set('auto',False)
        b.c.settings.set('external',False)
        b.c.settings.set('refresh',False)
        b.delay=9999
        if start:
            b.run('join',B)
            self.assertEqual(b.events[-1][0],'dhcp_timeout')
            self.assertEqual(b.steps,['drop','wpa','cache','start'])
        return b

    def choose(self,b,net=C):
        b.delay=0
        b.run('join',net)

    def done(self,b,net=C):
        self.assertEqual(b.ops('wpa'),[B,net])
        self.assertEqual(b.s['net'],net)
        self.assertEqual(b.events[-1][0],'ready')
        self.assertTrue(manager.ready(b.events[-1][1]))
        self.assertEqual(b.steps.count('drop'),2)
        self.assertEqual(b.steps.count('start'),2)
        self.assertFalse(b.ops('open') or b.ops('radio_on') or b.ops('radio_off') or b.ops('renew'))

    def test_request_phases(self):
        for state in ('SELECTING','REQUESTING','PRE_BOUND'):
            for target in (A,C):
                with self.subTest(state=state,target=target):
                    b=self.make()
                    b.s.update(lease=state,tentative=state=='PRE_BOUND')
                    self.choose(b,target)
                    self.done(b,target)

    def test_bound_during_recheck(self):
        for route in (True,False):
            b=self.make()
            b.ack_at=b.t+.1
            if not route:b.schedule=[(b.t+.1,dict(gateway='',gateways=[],route=False,ack_match=False))]
            self.choose(b)
            self.done(b)
            self.assertEqual(b.steps.count('ACK'),2)

    def test_bound_at_helper_entry(self):
        b=self.make()
        def intercept(name,**kw):
            if name=='drain' and not b.ops('drain')[1:]:b.ack_at=b.t
            return b.call(name,**kw)
        b.c.call=intercept
        self.choose(b)
        self.done(b)
        self.assertEqual(len(b.ops('drain')),3)

    def test_wrong_address_not_just_missing_route(self):
        b=self.make()
        b.s=port(B,2)
        b.s.update(ack_match=False,ack_address_match=False)
        old=b.steps.copy()
        self.choose(b)
        self.assertEqual(b.steps,old)
        self.assertFalse(manager.ready(b.events[-1][1]))

    def test_stale_or_other_owner(self):
        for field,v in [('epoch',6),('started_ns',8000),('stops',8),('fw_faults',1),('port_valid',False),
                        ('agent_id','another'),('client_busy',True),('client_unsafe',True),('dhcp_sent',0),
                        ('dhcp_recv',-1),('managed',True),('config','static'),('primary',True),
                        ('checking_radio',1),('lease','INIT_REBOOT'),('rcs',{'dhcp':124})]:
            with self.subTest(field=field):
                b=self.make()
                b.s[field]=v
                old=b.steps.copy()
                self.choose(b)
                self.assertEqual(b.steps,old)
                self.assertFalse(manager.ready(b.events[-1][1]))

    def test_no_new_rights_after_restart(self):
        for case in ('same','boot','changed_profile','missing','pause','revoked','replacement'):
            with self.subTest(case=case):
                b=self.make()
                b.c.close()
                if case=='changed_profile':b.p.save(B,'2'*64)
                if case=='missing': b.p.forget(B)
                if case=='pause': b.p.manual(True)
                if case=='revoked': b.c.settings.profile(B,(False,0))
                if case=='replacement': priv.client_stamp(b.s,'local',True)
                b.new()
                b.c.boot=('f' if case=='boot' else 'd')*12
                fresh_list(b)
                old=b.steps.copy()
                self.choose(b)
                if case=='same':self.done(b)
                else:self.assertEqual(b.steps,old)

    def test_agent_disappears_or_counters_retreat(self):
        for case in ('absent','restarted','reset','control'):
            b=self.make()
            b.s['dhcp_sent']=6
            b.run()
            orig=b.s.copy()
            if case=='absent':b.s=empty(b.s)
            if case=='restarted':b.s['agent_id']='wrong'
            if case=='reset':b.s['dhcp_sent']=1
            if case=='control':b.s['managed']=True
            b.run()
            b.s=orig
            old=b.steps.copy()
            self.choose(b)
            self.assertEqual(b.steps,old,case)

    def test_endless_change_is_bounded(self):
        b=self.make()
        def unstable(name,**kw):
            if name=='status':b.s['route_id']+='x'
            return b.call(name,**kw)
        b.c.call=unstable
        start=b.t
        self.choose(b)
        self.assertLess(b.t-start,1)
        self.assertEqual(b.steps.count('drop'),1)
        self.assertEqual(b.events[-1][0],'client_busy')

    def test_legacy_or_corrupt_receipt(self):
        for case in ('legacy','malformed','truncated','stale'):
            b=self.make()
            b.c.close()
            path=b.c.guard_path
            raw=path.read_text()
            guard=json.loads(raw)
            for item in (B[0],B[1],A[1],'1'*64):self.assertNotIn(item,raw)
            if case=='legacy':guard.pop('client',None)
            if case=='malformed':guard['client']={'stamp':'x'}
            if case=='stale':guard['client']['stamp']='f'*64
            path.write_text(raw[:62] if case=='truncated' else json.dumps(guard))
            b.new()
            b.c.boot='d'*12
            fresh_list(b)
            old=list(b.steps)
            self.choose(b)
            self.assertEqual(b.steps,old)
            if case in ('malformed','truncated'):self.assertTrue(b.c.guard_error)

    def test_declined_wpa_returns_source_once(self):
        b=self.make()
        def reject(n,**kw):
            if n=='wpa':return dict(rc=16,stage='ioctl')
            return b.call(n,**kw)
        b.c.call=reject
        self.choose(b)
        self.assertEqual(b.events[-1][0],'source_restored')
        self.assertEqual(b.s['net'],B)
        for i in range(10):b.tick(50);b.run()
        self.assertEqual(b.steps.count('start'),2)
        self.assertEqual(b.steps.count('drop'),2)

    def test_lost_stop_reply(self):
        b=self.make()
        def lost(n,**kw):
            r=b.call(n,**kw)
            return dict(rc=124,stage='pfexec') if n=='drain' else r
        b.c.call=lost
        self.choose(b)
        self.assertEqual(b.s['net'],B)
        self.assertEqual(b.ops('wpa'),[B])
        self.assertEqual(b.steps.count('start'),2)
        self.assertTrue(manager.ready(b.events[-1][1]))

    def test_late_old_ack_after_wpa(self):
        b=self.make()
        def late(n,**kw):
            r=b.call(n,**kw)
            if n=='wpa':
                b.s.update(address='192.0.2.17',ip=True,lease='BOUND',ack_id='B',route=True,
                           gateway='192.0.2.1',rcs={'dhcp':0},ack_match=True)
            return r
        b.c.call=late
        self.choose(b)
        self.assertEqual(b.steps.count('start'),1)
        self.assertFalse(manager.ready(b.events[-1][1]))
        self.assertFalse(b.c.pending_lease['confirmed'])

    def test_no_drop_if_uncertain_start(self):
        b=self.make(False)
        def lost(n,**kw):
            r=b.call(n,**kw)
            return dict(rc=124,stage='pfexec') if n=='fresh' else r
        b.c.call=lost
        b.run('join',B)
        old=list(b.steps)
        b.c.call=b.call
        self.choose(b)
        self.assertEqual(b.steps,old)
        self.assertEqual(b.events[-1][0],'client_unknown')

    def test_expired_choice_or_profile_while_stopping(self):
        for case in ('old','forget','revoked'):
            b=self.make()
            def helper(n,**kw):
                r=b.call(n,**kw)
                if n=='drain':
                    if case=='old':b.tick(30)
                    if case=='forget':b.p.forget(C)
                    if case=='revoked':b.c.settings.profile(B,(False,0))
                return r
            b.c.call=helper
            self.choose(b)
            self.assertEqual(b.ops('wpa'),[B])
            self.assertEqual(b.steps.count('start'),1 if case=='revoked' else 2)

    def test_bound_replaced_while_route_missing(self):
        b=self.make()
        b.s=port(B,2)
        b.s.update(ack_match=False,route=False,gateway='',gateways=[])
        b.run()
        b.s['ack_id']='unrelated'
        self.choose(b)
        self.assertEqual(b.steps.count('drop'),1)
        self.assertFalse(manager.ready(b.events[-1][1]))

    def test_tentative_must_clear(self):
        for delay in (None,.2):
            b=self.make()
            b.s.update(lease='PRE_BOUND',tentative=True)
            b.clear_tentative=False
            if delay:b.schedule=[(b.t+delay,dict(tentative=False))]
            self.choose(b)
            if delay:self.done(b)
            else:
                self.assertEqual(b.ops('wpa'),[B])
                self.assertTrue(b.s['tentative'])
                self.assertEqual(b.steps.count('start'),1)

    def test_ownerless_choices_are_denied(self):
        for choice in ('renew','same','different','open'):
            b=self.make()
            b.s.update(agent_id='new-generation')
            old=b.steps.copy()
            if choice=='renew':b.run('renew')
            else:b.run('join',dict(same=B,different=C,open=D)[choice])
            self.assertEqual(b.steps,old,choice)

    def test_renew_changed_and_old_proofs(self):
        for reason in ('missing','old','new_run','reboot'):
            b=self.make()
            if reason=='missing': b.c.pending_lease=None
            if reason=='old': b.c.pending_lease.pop('client')
            if reason=='new_run': b.s.update(epoch=8)
            if reason=='reboot': b.c.boot='a'*12
            old=b.steps.copy()
            b.run('renew')
            self.assertEqual(old,b.steps,reason)

    def test_real_queue(self):
        for boundary in ('start','wait','retire'):
            for intent in ('replace','off','leave','close'):
                with self.subTest(boundary=boundary,intent=intent):
                    b=self.make(start=boundary=='retire',worker=True)
                    m=b.c
                    hit,go,done=threading.Event(),threading.Event(),threading.Event()
                    def intercept(n,**kw):
                        r=b.call(n,**kw)
                        if (not hit.is_set() and ((boundary=='start' and n=='fresh') or
                            (boundary=='wait' and n=='status' and b.t>=2 and b.s['net']==B)
                            or (boundary=='retire' and n=='drain'))):
                            hit.set()
                            if not go.wait(5):raise RuntimeError('deadline')
                        return r
                    def notify(g,key,s,extra):
                        b.events.append((key,s,extra))
                        if hit.is_set() and key in ('ready','disabled','off','client_unknown','failed','lost','conflict'):
                            done.set()
                    m.notify=notify
                    m.call=intercept
                    self.assertTrue(m.submit('join',C if boundary=='retire' else B))
                    m.thread.start()
                    target=A if boundary=='retire' else C
                    try:
                        self.assertTrue(hit.wait(4))
                        if intent=='replace':
                            b.delay=0
                            self.assertTrue(m.submit('join',target))
                        elif intent=='close':m.close()
                        else:self.assertTrue(m.submit('power_off' if intent=='off' else 'leave'))
                        go.set()
                        if intent!='close':
                            self.assertTrue(done.wait(5),(b.steps,b.events[-1][0]))
                    finally:
                        go.set()
                        m.close()
                        m.thread.join(5)
                    self.assertFalse(m.thread.is_alive())
                    if intent=='replace':self.done(b,target)
                    else:
                        self.assertEqual(b.steps.count('start'),1)
                        self.assertEqual(b.ops('wpa'),[B])
                        if intent=='off':self.assertIn('radio_off',b.steps)

    def test_native_client_observations(self):
        sample='iwx0 SELECTING 2 0 0 [PRIMARY]'
        for extra,busy,unsafe in (('',False,False),(' [BUSY]',True,False),
                                    (' [FAILED]',False,True),('\n'+sample,False,True)):
            s=axio.decode('','',sample+extra,'','disabled')
            self.assertEqual((s['client_busy'],s['client_unsafe']),(busy,unsafe))
        with patch.object(priv,'command',return_value=(0,'19\n')),patch('priv.os.stat') as st:
            st.return_value.st_mode=0o040755
            st.return_value.st_ino=18
            st.return_value.st_ctime_ns=880
            key=priv.agent_id()
            st.return_value.st_ctime_ns+=1
            self.assertTrue(key and key!=priv.agent_id())
        with patch.object(priv,'command',return_value=(0,'19\n20\n')):
            self.assertFalse(priv.agent_id())

    def test_root_receipt_lifecycle(self):
        with tempfile.TemporaryFile() as f, patch.object(priv,'_control',f.fileno()):
            # Model only the uid of an isolated temporary file. Real
            # pread/pwrite/fsync, same offsets, no system lock or pfexec.
            stat=os.fstat(f.fileno())
            with patch('priv.os.fstat',return_value=Mock(st_mode=stat.st_mode,st_uid=0,st_nlink=1)):
                s=port(B,2)
                tag=priv.client_stamp(s,'agent1',True)
                self.assertEqual(len(tag),64)
                self.assertEqual(priv.client_stamp(s,'agent1'),tag)
                self.assertNotEqual(priv.client_stamp(s,'agent2'),tag)
                self.assertNotEqual(priv.client_stamp(port(B,3),'agent1'),tag)
                self.assertNotEqual(priv.client_stamp(s,'agent1',True),tag)
                os.ftruncate(f.fileno(),4)
                self.assertFalse(priv.client_stamp(s,'agent1'))

    def test_last_helper_check(self):
        for change in ('cancel','route','busy','other','port','counter','ip'):
            b=self.make()
            state=b.c.sample(0)
            stamp=b.c.pending_lease['client']['stamp']
            req=dict(net=B,generation=[2,200],client_stamp=stamp,client_proof=priv.client_key(state))
            changed=dict(state)
            if change=='route':changed['route_id']='changed'
            if change=='busy':changed['client_busy']=True
            if change=='other':changed['managed']=True
            if change=='port':changed['epoch']=42
            if change=='counter':changed['dhcp_sent']+=1
            if change=='ip':changed.update(ip=True,address='192.0.2.19')
            stop=Mock()
            checks=iter([False,False,True])
            with patch.object(priv,'snapshot',side_effect=[state,changed]):
                r=priv.perform('drain',req,stop,cancelled=lambda:change=='cancel' and next(checks))
            stop.assert_not_called()
            self.assertEqual(r,dict(rc=17,stage='guard'))

    def test_retire_no_client_loop(self):
        b=self.make()
        def intercept(name,**kw):
            if name=='drain':return dict(rc=2,stage='drop')
            return b.call(name,**kw)
        b.c.call=intercept
        self.choose(b)
        for i in range(40):
            b.tick(30)
            b.run()
        self.assertEqual(b.steps,['drop','wpa','cache','start'])
        self.assertEqual(b.ops('wpa'),[B])
if __name__=='__main__':unittest.main(verbosity=2)
