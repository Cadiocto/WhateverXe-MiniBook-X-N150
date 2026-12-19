"""Transactional handovers. OS and radio are synthetic, workers and guards are real."""
import json,tempfile,threading,time,unittest
from unittest.mock import patch
from fixtures import A,B,C,D,E,row,manager,controller
from test_rc5 import Bench,port,empty
import priv,reach

class Moves(unittest.TestCase):
    def bench(self,threads=False):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        if not threads:
            gate=patch('reach.threading.Thread.start')
            gate.start()
            self.addCleanup(gate.stop)
        b=Bench(root.name)
        b.c.last_good=A
        self.addCleanup(b.c.close)
        return b

    def idle(self,b):
        for i in range(8):
            b.tick(32)
            b.run()

    def test_abort_before_drop(self):
        for case in ('stale','removed','expired','psk','guard','cancel'):
            b=self.bench()
            def call(name,**kw):
                if name=='drain':
                    if case=='guard':return dict(rc=16,stage='guard')
                    if case=='cancel':return dict(rc=125,stage='pfexec')
                return b.call(name,**kw)
            b.c.call=call
            if case=='stale': b.c.stale=True
            if case=='removed': b.p.forget(B)
            if case=='expired': b.tick(46)
            if case=='psk': b.c.aps[1]['psk']=False
            b.run('join',B)
            self.assertEqual(b.steps,[],case)
            self.assertTrue(manager.ready(b.c.sample(0)))

    def test_target_changed_during_drop(self):
        for case in ('gone','profile','target_key','target_security','deadline','drop_reply'):
            with self.subTest(case=case):
                b=self.bench()
                b.c.prefs['auto']=False
                def call(name,**kw):
                    r=b.call(name,**kw)
                    if name=='drain':
                        if case=='gone': b.c.aps=[]
                        if case=='profile': b.p.forget(B)
                        if case=='target_key': b.p.save(B,'2'*64)
                        if case=='target_security': b.c.aps[1]['psk']=False
                        if case=='deadline': b.tick(46)
                        if case=='drop_reply': return dict(rc=124,stage='pfexec')
                    return r
                b.c.call=call
                b.run('join',B,*(['synthetic-value',False] if case=='deadline' else []))
                self.assertEqual(b.steps,['drop','cache','start','ACK'])
                self.assertEqual(b.events[-1][0],'source_restored')
                self.assertTrue(manager.ready(b.c.sample(0)))
                self.assertEqual(b.c.watch.status,'checking')
                self.assertEqual(b.check()['probe'],'internet')
                self.idle(b)
                self.assertFalse(b.ops('wpa') or b.ops('renew') or b.ops('radio_off'))
                self.assertEqual(b.steps.count('start'),1)

    def test_source_permission_or_control_revoked(self):
        for case in ('forbidden','forget','manual','replace','managed','config','new_run','other_ap','disabled','fw'):
            with self.subTest(case=case):
                b=self.bench()
                def call(name,**kw):
                    r=b.call(name,**kw)
                    if name=='drain':
                        if case=='forbidden':b.c.settings.profile(A,(False,0))
                        if case=='forget':b.p.forget(A)
                        if case=='manual':b.p.manual(True)
                        if case=='replace':b.p.save(A,'3'*64)
                        if case=='managed':b.s.update(managed=True)
                        if case=='config':b.s.update(config='static')
                        if case=='new_run':b.s=empty(port(A,7))
                        if case=='other_ap':b.s=empty(port(C,11))
                        if case=='disabled':b.s['survey']['disabled']=True
                        if case=='fw':b.s.update(fw_faults=1)
                    return r
                b.c.call=call
                b.run('join',B)
                if case!='disabled':self.idle(b)
                self.assertEqual(b.steps,['drop'],case)
                self.assertNotEqual(b.c.watch.status,'internet')

    def test_no_authority_no_drop(self):
        b=self.bench()
        b.c.settings.profile(A,(False,0))
        def call(name,**kw):
            if name=='wpa':
                self.assertIn('held_source',kw)
                return dict(rc=16,stage='guard')
            return b.call(name,**kw)
        b.c.call=call
        b.run('join',B)
        self.assertEqual(b.steps,[])
        self.assertTrue(manager.ready(b.c.sample(0)))

    def test_delayed_wpa_or_unknown_outcome(self):
        for outcome in ('late','never','new','other','success_late'):
            with self.subTest(outcome=outcome):
                b=self.bench()
                b.c.prefs['auto']=False
                def call(name,**kw):
                    if name=='wpa':
                        b.steps.append('attempt')
                        if outcome=='new': b.s=empty(port(B,3))
                        if outcome=='other': b.s=empty(port(C,4))
                        if 'late' in outcome: b.schedule=[(1.7,empty(port(B,8)))]
                        return dict(rc=0 if outcome=='success_late' else 124,stage='ioctl_wait')
                    return b.call(name,**kw)
                b.c.call=call
                b.run('join',B,'new-synthetic-key',True)
                if outcome=='other':
                    self.assertEqual(b.steps,['drop','attempt'])
                    self.assertNotEqual(b.events[-1][0],'ready')
                else:
                    self.assertEqual(b.steps,['drop','attempt','cache','start','ACK'])
                    self.assertEqual(b.s['net'],A if outcome=='never' else B)
                    self.assertTrue(manager.ready(b.c.sample(0)))
                    self.assertEqual(b.check()['probe'],'internet')
                if outcome!='success_late':self.assertEqual(b.p.get(B),'1'*64)

    def test_dhcp_does_not_prove_web(self):
        for case,probe in [('web','partial'),('wan','unreachable'),('nss','dns_down'),('vpn','other_route')]:
            b=self.bench()
            def call(name,**kw):
                return dict(rc=16,stage='guard') if name=='wpa' else b.call(name,**kw)
            b.c.call=call
            b.check()
            b.access=case
            b.delay=.9
            b.run('join',C)
            self.assertEqual(b.c.watch.status,'checking')
            for _ in range(3):
                self.assertEqual(b.check()['probe'],probe)
                b.tick(31)
            self.assertEqual(b.steps,['drop','cache','start','ACK'])
            self.assertFalse(b.c.prefs['switch'])
            self.assertEqual(b.s['net'],A)

    def test_no_ack_no_loop(self):
        for case in ('timeout','error','foreign','missing_ack','route'):
            b=self.bench()
            def call(name,**kw):
                if name=='wpa':return dict(rc=16,stage='guard')
                if name=='fresh':
                    if case=='error':return dict(rc=16,stage='start')
                    if case=='foreign':b.s=port(A,1)
                    if case=='timeout':b.delay=10000
                r=b.call(name,**kw)
                if name=='status' and 'start' in b.steps:
                    if case=='missing_ack':r['state'].update(ack_match=False)
                    if case=='route':r['state'].update(route=False)
                return r
            b.c.call=call
            b.run('join',C)
            self.idle(b)
            self.assertLessEqual(b.steps.count('start'),1,case)
            self.assertNotIn('source_restored',[k for k,s,e in b.events],case)
            self.assertEqual(b.steps.count('drop'),1)
            self.assertFalse(b.ops('renew'))
            if case=='foreign':self.assertEqual(b.steps,['drop'])

    def test_ownership_race_in_helper(self):
        for field,value in [('epoch',2),('route_id','other'),('resolver_id','other'),('address','192.0.2.3'),
                ('managed',True),('config','static'),('port_valid',False),('net',B)]:
            s=empty(port(A,1))
            data=dict(net=A,generation=priv.generation(s),empty_proof=priv.probe_key(s))
            with patch.object(priv,'snapshot',side_effect=[s,dict(s,**{field:value})]),patch.object(priv,'discard_cache') as cache:
                r=priv.perform('fresh',data,lambda *a:self.fail(field))
                self.assertNotEqual(r['rc'],0)
                cache.assert_not_called()

    def test_restart_after_confirmed_drop(self):
        for stage in ('wpa','drain','fresh'):
            b=self.bench()
            b.c.settings.set('auto',False)
            def call(name,**kw):
                if name=='wpa':
                    if stage=='wpa': b.c.close()
                    return dict(rc=16,stage='guard')
                r=b.call(name,**kw)
                if name==stage: b.c.close()
                return r
            b.c.call=call
            with self.assertRaises(controller.Cancelled): b.run('join',C)
            self.assertFalse(b.ops('wpa'))
            marker=(b.p.new/'lease-pending').read_text()
            for item in (A[1],A[0],B[1],C[1],'1'*64):
                self.assertNotIn(item,marker)
            b.new()
            b.c.prefs['refresh']=False
            b.run()
            self.idle(b)
            self.assertEqual(b.steps.count('start'),1,stage)
            self.assertFalse(b.ops('renew') or b.ops('wpa'))
            if stage!='fresh':self.assertTrue(manager.ready(b.c.sample(0)))
            b.c.close()

    def test_new_choice_after_spent_start(self):
        b=self.bench()
        def backend(name,**kw):
            if name=='wpa':return dict(rc=16,stage='guard')
            if name=='fresh':return dict(rc=125,stage='start')
            return b.call(name,**kw)
        b.c.call=backend
        b.run('join',B)
        self.assertEqual(b.steps,['drop'])
        self.assertEqual(b.events[-1][0],'source_failed')
        b.c.call=b.call
        b.tick(8)
        b.run()
        self.assertEqual(b.steps,['drop'])
        b.run('join',C)
        self.assertEqual(b.s['net'],C)
        self.assertEqual(b.steps,['drop','wpa','cache','start','ACK'])
        self.assertEqual(b.check()['probe'],'internet')

    def test_replace_queued_choice(self):
        b=self.bench()
        self.assertTrue(b.c.submit('join',B))
        self.assertTrue(b.c.submit('join',C))
        self.assertEqual(b.c.pending,('join',(C,)))
        b.c.submit('leave')
        b.c.submit('join',A)
        self.assertEqual(b.c.pending,('leave',()))

    def test_drop_completion_after_timeout(self):
        b=self.bench()
        b.c.prefs['auto']=False
        def call(name,**kw):
            if name=='drain':
                b.steps.append('drop')
                b.schedule=[(1.0,empty(b.s))]
                return dict(rc=124,stage='drop')
            return b.call(name,**kw)
        b.c.call=call
        b.run('join',B)
        self.assertEqual(b.steps,['drop','cache','start','ACK'])
        self.assertEqual(b.events[-1][0],'source_restored')
        self.assertEqual(b.check()['probe'],'internet')

    def test_recovery_requires_ack_identity(self):
        b=self.bench()
        def call(name,**kw):
            if name=='wpa': return dict(rc=16,stage='guard')
            r=b.call(name,**kw)
            if name=='status' and 'start' in b.steps:r['state']['ack_id']=''
            return r
        b.c.call=call
        b.run('join',B)
        self.assertFalse(manager.ready(b.c.sample(0)))
        self.assertNotEqual(b.c.watch.status,'internet')
        self.idle(b)
        self.assertEqual(b.steps.count('start'),1)
        b.c.call=b.call
        self.assertTrue(manager.ready(b.c.sample(0)))

    def test_change_during_recovery_guard(self):
        for case in ('one_route_change','constant_change','lost_reply','queued_off','new_privilege'):
            with self.subTest(case=case):
                b=self.bench()
                calls=[]
                def call(name,**kw):
                    if name=='wpa':return dict(rc=16,stage='guard')
                    if name=='fresh':
                        calls.append(kw)
                        if case=='lost_reply':
                            b.call(name,**kw)
                            return dict(rc=124,stage='pfexec')
                        if len(calls)==1 or case=='constant_change':
                            b.s['route_id']='changed-'+str(len(calls))
                            if case=='queued_off':b.c.pending=('power_off',())
                            if case=='new_privilege':b.p.save(A,'3'*64)
                    return b.call(name,**kw)
                b.c.call=call
                b.run('join',B)
                self.assertEqual(len(calls),2 if case in ('one_route_change','constant_change') else 1)
                self.assertEqual(b.steps.count('start'),int(case in ('one_route_change','lost_reply')))
                self.assertEqual(manager.ready(b.c.sample(0)),case=='one_route_change')
                self.assertFalse(b.ops('wpa') or b.ops('renew'))

    def test_final_privileged_guard(self):
        for case in ('cancel','config','route','port'):
            with self.subTest(case=case):
                s=empty(port(A,1))
                changed=dict(s)
                if case=='config': changed.update(config='missing')
                if case=='route': changed.update(route_id='other')
                if case=='port': changed.update(port_valid=False)
                data=dict(net=A,generation=priv.generation(s),empty_proof=priv.probe_key(s))
                with patch.object(priv,'snapshot',side_effect=[s,s,changed]),patch.object(priv,'discard_cache') as cache:
                    result=priv.perform('fresh',data,lambda *a:self.fail(case),
                                        cancelled=lambda:case=='cancel' and cache.called)
                    self.assertNotEqual(result['rc'],0)

    def test_corrupt_move_fails_closed(self):
        b=self.bench()
        path=b.p.new/'lease-pending'
        for move in ('wrong-type',dict(spent=False),dict(spent=1)):
            data=json.loads(path.read_text())
            data['move']=move
            path.write_text(json.dumps(data))
            b.c.close()
            b.new()
            self.assertTrue(b.c.guard_error)
            b.run('join',B)
            self.assertFalse(b.steps)

    def test_foreign_agent_before_target_start(self):
        for result in ('lost','submitted'):
            b=self.bench()
            def call(name,**kw):
                if name=='fresh':
                    # Port verified, then a different dhcpagent has claimed
                    # the address before the privileged helper snapshots it.
                    b.s=port(B,2)
                    b.s['ack_id']='unexpected'
                r=b.call(name,**kw)
                if name=='wpa' and result=='lost':return dict(rc=124,stage='ioctl_wait')
                return r
            b.c.call=call
            b.run('join',B)
            self.idle(b)
            self.assertEqual(b.steps,['drop','wpa'])
            self.assertNotEqual(b.c.watch.status,'internet')

    def test_async_intents(self):
        for action in ('power_off','leave','second','forget','exit'):
            with self.subTest(action=action):
                b=self.bench(threads=True)
                m=b.c
                m.prefs.update(auto=False,external=False)
                arrived,go,done=threading.Event(),threading.Event(),threading.Event()
                def backend(name,**kw):
                    out=b.call(name,**kw)
                    if name=='drain':
                        arrived.set()
                        if not go.wait(5):raise RuntimeError('deadline')
                    return out
                def notify(g,key,s,extra):
                    if (key in ('disabled','off') or key=='ready' and s['net']==C or
                            action=='forget' and key=='source_failed'):
                        done.set()
                m.call=backend
                m.notify=notify
                m.submit('join',B)
                m.thread.start()
                try:
                    self.assertTrue(arrived.wait(3))
                    if action=='second': self.assertTrue(m.submit('join',C))
                    elif action=='forget': m.submit('forget',A)
                    elif action=='exit': m.close()
                    else: m.submit(action)
                    go.set()
                    if action!='exit':self.assertTrue(done.wait(4),(action,b.steps,b.logs[-2:]))
                finally:
                    go.set()
                    m.close()
                    m.thread.join(4)
                self.assertFalse(m.thread.is_alive())
                if action=='second':
                    self.assertEqual(b.ops('wpa'),[C])
                    self.assertEqual(b.steps.count('start'),1)
                    self.assertEqual(b.s['net'],C)
                else:
                    self.assertNotIn('start',b.steps)
                    self.assertNotIn('wpa',b.steps)

if __name__=='__main__':
    unittest.main(verbosity=2)
