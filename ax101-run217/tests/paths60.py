"""Follow-up checks on both copies of the real Tray. Only model interfaces and peers."""
import sys,unittest,json,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from tl57_paths import scene,dispatch,A,B,C,D,row,manager,storage,priv,ap,lost,go
M=ap(44,C[0])

def enter(b,src=M):
    b.delay=.2
    b.aps[:]=[row(A),row(B),row(D),dict(row(src),psk=True)] if src!=D else [row(A),row(B),row(D)]
    dispatch(b,'scan')
    if src==D:dispatch(b,'join_open',src,False)
    else:dispatch(b,'join',src)
    assert b.s['net']==src and manager.ready(b.sample()),(src,b.events[-1][0],b.steps)

def reopen(b,live=True):
    b.c.close()
    b.c.thread.join(4)
    assert not b.c.thread.is_alive()
    b.p=storage.Profiles(b.home)
    b.new()
    b.c.boot='d'*12
    if live:dispatch(b,'poll')

def away(b,dst):
    lost(b,dst)
    # For detached samples the old fixture does not recompute IFF_DHCP on DROP.
    old=b.now
    def flags(*args):
        s=old(*args)
        return dict(s,client_attached=s['rcs']['dhcp']==0) if not s.get('net') else s
    b.now=flags
    b.aps[:]=[row(dst),row(D,'excellent')]
    b.tick(4)
    dispatch(b,'poll')

class Origin(unittest.TestCase):
    def test_exact_live_radio_only(self):
        for seen in (False,True):
            with self.subTest(seen=seen),scene(worker=True) as b:
                enter(b)
                reopen(b,seen)
                before=len(b.steps)
                away(b,B)
                self.assertEqual(b.steps[before:],['drop','wpa','cache','start','ACK'] if seen else [])
                self.assertEqual(manager.ready(b.sample()),seen)
                self.assertNotIn(M[1],b.p.all())
                self.assertEqual(b.p.get(C),'1'*64)
                self.assertIsNone(b.c.binding)

    def test_rotated_never_revives_replaced_owner(self):
        for fault in ('duplicate','key','rename','forget','revoked','new_boot','other_run','other_port',
                      'old_format','new_agent','broken_file','forgot_alias','stale_stamp','changed_after'):
            with self.subTest(fault=fault),scene(worker=True) as b:
                enter(b)
                before=len(b.steps)
                if fault=='duplicate':b.p.save(ap(45,C[0]),'1'*64)
                if fault=='key':b.p.save(C,'3'*64)
                if fault=='rename':b.p.save(['renamed',C[1],C[2]],'1'*64)
                if fault=='forget':b.p.forget(C)
                if fault=='revoked':b.c.settings.profile(C,(False,0))
                if fault=='broken_file':storage.write(b.p.new/'invalid.json','{}')
                if fault=='forgot_alias':b.p.forget(M)
                if fault in ('old_format','stale_stamp'):
                    g=b.c.pending_lease.copy()
                    if fault=='old_format':del g['client']
                    else:g['client']['stamp']='f'*64
                    storage.save_guard(b.p.new,g)
                reopen(b,False)
                if fault=='new_boot':b.c.boot='e'*12
                if fault=='other_run':b.s['started_ns']+=2
                if fault=='other_port':b.s['net']=ap(43,C[0])
                if fault=='new_agent':b.client='other'
                dispatch(b,'poll')
                if fault=='changed_after':b.p.save(C,'1'*64)
                away(b,B)
                dispatch(b,'scan')
                if b.c.fresh(B):dispatch(b,'join',B)
                self.assertEqual(b.steps[before:],[])
                self.assertFalse(b.ops('open'))

    def test_pid_reuse(self):
        import types,stat
        proc=lambda n:types.SimpleNamespace(st_mode=stat.S_IFDIR,st_ctime_ns=n,st_ino=5)
        with patch.object(priv,'command',return_value=(0,'253')),patch.object(priv.os,'stat',side_effect=[proc(1),proc(2)]):
            a=priv.agent_id()
            v=priv.agent_id()
        self.assertTrue(a and v and a!=v)

class Sequence(unittest.TestCase):
    def test_long_home_chain(self):
        for age in (119,120,121,3601):
            with self.subTest(age=age),scene(worker=True) as b:
                enter(b)
                b.tick(age)
                dispatch(b,'scan')
                if age>=120:self.assertIsNone(b.c.binding)
                dispatch(b,'join',B)
                self.assertEqual(b.s['net'],B)
                self.assertTrue(manager.ready(b.sample()))
                self.assertTrue(b.c.pending_lease.get('client',{}).get('origin'))
                for dst in (A,B,C,A):
                    before=len(b.steps)
                    away(b,dst)
                    self.assertTrue(manager.ready(b.sample()))
                    self.assertEqual(b.s['net'],dst)
                    self.assertEqual(b.steps[before:],['drop','wpa','cache','start','ACK'])
                self.assertFalse(b.ops('open') or b.ops('radio_off') or b.ops('renew'))

    def test_old_grant_cannot_hide_new_agent(self):
        for failure in ('stale','agent','policy','duplicate','target','changed_boot','run','busy','cache'):
            with self.subTest(failure=failure),scene(worker=True) as b:
                enter(b)
                b.tick(300)
                dispatch(b,'scan')
                before=len(b.steps)
                if failure=='stale':b.tick(50)
                if failure=='policy':b.c.settings.profile(C,(False,0))
                if failure=='duplicate':b.p.save(ap(51,C[0]),'2'*64)
                if failure=='target':b.p.forget(B)
                if failure=='changed_boot':b.c.boot='b'*12
                if failure in ('agent','run','busy','cache'):
                    real=b.c.call
                    def boundary(name,**kw):
                        if name=='drain':
                            if failure=='agent':b.client='other'
                            if failure=='run':b.s['epoch']+=1
                            if failure=='busy':b.s['client_busy']=True
                            if failure=='cache':b.s.update(client_unsafe=True,managed=True)
                        return real(name,**kw)
                    b.c.call=boundary
                dispatch(b,'join',B)
                self.assertEqual(b.steps[before:],[])

    def test_foreign_before_fresh(self):
        with scene(worker=True) as b:
            enter(b)
            b.tick(202)
            dispatch(b,'scan')
            old=b.c.call
            def race(name,**kw):
                if name=='fresh':
                    b.client='other'
                    b.s.update(lease='SELECTING',rcs={'dhcp':0},dhcp_sent=1)
                return old(name,**kw)
            b.c.call=race
            n=len(b.steps)
            dispatch(b,'join',B)
            self.assertEqual(b.steps[n:],['drop','wpa'])
            self.assertFalse(manager.ready(b.sample()))
class Exit(unittest.TestCase):
    def begin(self,b,src):
        if src==C:b.c.settings.profile(C,(False,0))
        enter(b,src)
        c=b.c.pending_lease['client']
        self.assertTrue(c.get('exit') and not c['origin'])
        self.assertFalse(b.c.settings.profile(src)[0])
        self.assertIsNone(b.c.move_ticket(b.sample()))
        self.assertNotIn(src[1],b.c.open_grants())
        self.assertFalse(b.c.prefs['auto'] or b.c.prefs['switch'])

    def test_explicit_while_active_or_after_loss(self):
        for src in (C,D):
            for state in ('live','lost','reopen','flag'):
                with self.subTest(src=src[2],state=state),scene(worker=True,auto=False) as b:
                    self.begin(b,src)
                    if state=='reopen':reopen(b)
                    n=len(b.steps)
                    if state=='flag':
                        lost(b,B)
                        b.s.update(client_attached=True)
                    elif state!='live':away(b,B)
                    for i in range(3):
                        b.tick(8)
                        dispatch(b,'poll')
                    dispatch(b,'scan')
                    self.assertEqual(b.steps[n:],[])
                    dispatch(b,'join',B)
                    self.assertEqual(b.steps[n:],['drop','wpa','cache','start','ACK'])
                    self.assertEqual(b.s['net'],B)
                    self.assertTrue(manager.ready(b.sample()))
                    self.assertFalse(b.c.settings.profile(src)[0] or b.c.prefs['auto'])
                    self.assertEqual(b.ops('open'),[D] if src==D else [])

    def test_revocation_or_unproven(self):
        for src in (C,D):
            for fault in ('revoke','key','old_guard','agent','boot','busy','manual_pause','same_again'):
                with self.subTest(src=src[2],fault=fault),scene(worker=True,auto=False) as b:
                    if fault=='revoke':
                        if src==D:
                            b.delay=.2
                            dispatch(b,'scan')
                            dispatch(b,'join_open',src,True)
                        else:enter(b,src)
                        self.assertTrue(b.c.settings.profile(src)[0])
                        b.c.settings.profile(src,(False,0))
                    else:self.begin(b,src)
                    n=len(b.steps)
                    if fault=='key':
                        if src==D:b.p.forget(D)
                        else:b.p.save(C,'2'*64)
                    if fault=='old_guard':b.c.pending_lease['client'].pop('exit')
                    if fault=='agent':b.client='other'
                    if fault=='boot':b.c.boot='0'*12
                    if fault=='busy':b.s.update(client_busy=True)
                    if fault=='manual_pause':b.p.manual(True)
                    if fault=='same_again':
                        b.c.settings.profile(src,(True,0))
                        b.c.settings.profile(src,(False,0))
                    lost(b,B)
                    if fault=='busy':b.s.update(client_busy=True)
                    dispatch(b,'scan')
                    dispatch(b,'join',B)
                    self.assertEqual(b.steps[n:],[])

    def test_flag_is_never_permission_for_start(self):
        for failure in ('destination','occupied_before_radio','occupied_before_start','stale_flag','lost_reply','stale_token'):
            with self.subTest(failure=failure),scene(worker=True,auto=False) as b:
                self.begin(b,D)
                n=len(b.steps)
                lost(b,B)
                b.s.update(client_attached=True)
                dispatch(b,'scan')
                prev=b.c.call
                def boundary(action,**kw):
                    if action=='wpa':
                        assert kw.get('radio_token')
                        if failure=='destination':kw['net']=A
                        if failure=='stale_token':kw['radio_token']='0'*64
                        if failure=='occupied_before_radio':
                            b.s.update(rcs={'dhcp':0},lease='SELECTING')
                            b.client='other'
                    if action=='fresh':
                        assert kw.get('empty_proof')
                        if failure=='occupied_before_start':
                            b.s.update(rcs={'dhcp':0},lease='SELECTING')
                            b.client='other'
                        if failure=='stale_flag':
                            old=b.now
                            b.now=lambda *a:dict(old(*a),client_attached=True)
                    result=prev(action,**kw)
                    if action=='drain' and failure=='lost_reply':
                        return dict(rc=124,stage='drop')
                    return result
                b.c.call=boundary
                dispatch(b,'join',B)
                allowed=failure in ('occupied_before_start','stale_flag')
                self.assertEqual(b.steps[n:],['drop','wpa'] if allowed else ['drop'])
                self.assertFalse(manager.ready(b.sample()))
if __name__=='__main__':unittest.main(verbosity=2)
