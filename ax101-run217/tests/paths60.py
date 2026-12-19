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

if __name__=='__main__':unittest.main(verbosity=2)
