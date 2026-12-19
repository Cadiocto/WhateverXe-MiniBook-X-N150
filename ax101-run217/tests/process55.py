"""SIGKILL the serial manager. Only synthetic ifconfig, AP and lock subsystems."""
import os, signal, tempfile
from types import SimpleNamespace
from unittest.mock import patch
from test_tl53 import Pending,fresh_list
from test_rc5 import B,C,empty,port,priv,manager

def crash(case,home,fd):
    b=Pending(home)
    b.c.boot='d'*12
    b.c.record(0,b.s,True,True)
    for k in ('auto','external','refresh'):
        b.c.settings.set(k,False)
    b.delay=9999
    pid=os.fork()
    if pid==0:
        def die():
            os.kill(os.getpid(),signal.SIGKILL)
        def boundary(name,**kw):
            if name=='wpa' and kw.get('net')==C and case=='after_stop':
                assert b.steps[-1]=='drop'
                die()
            if name=='status' and b.steps[-1:]==['start'] and case!='after_stop':
                assert b.c.pending_lease['client']['stamp']
                die()
            r=b.call(name,**kw)
            if name=='fresh' and case=='before_reply':
                assert r['rc']==0 and b.steps[-1]=='start'
                die()
            return r
        b.c.call=boundary
        b.run('join',B)
        b.run('join',C)
        os._exit(3)
    status=os.waitpid(pid,0)[1]
    assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGKILL,(case,status)
    b.c.close()
    b.s=empty(port(B,2))
    if case!='after_stop':
        b.s.update(lease='SELECTING',rcs={'dhcp':0},dhcp_sent=1,dhcp_recv=0,dhcp_bad=0)
    if case=='lost_nonce':os.ftruncate(fd,2)
    if case=='revoke':b.c.settings.profile(B,(False,0))
    b.tick(28)  # monotonic clock continues across process replacement
    b.new()
    b.c.boot=('f' if case=='other_boot' else 'd')*12
    fresh_list(b)
    b.delay=0
    if case=='after_stop':
        b.run()
        assert b.steps==['cache','start','ACK'] and b.s['net']==B,b.steps
    else:
        b.run('join',C)
        if case=='after_receipt':
            assert b.steps==['drop','wpa','cache','start','ACK'] and b.s['net']==C,b.steps
        else:
            assert not b.steps,(case,b.steps)
    old=b.steps.copy()
    for _ in range(10):
        b.tick(20)
        b.run()
    assert b.steps==old,b.steps
    assert manager.ready(b.c.sample(0))==(case in ('after_stop','after_receipt'))
    b.c.close()
    print('KILLED55',case,b.steps)

if __name__=='__main__':
    assert __debug__ and os.getuid()!=0
    for case in ('before_reply','after_receipt','lost_nonce','other_boot','revoke','after_stop'):
        with tempfile.TemporaryDirectory() as h,tempfile.TemporaryFile() as lock:
            fd=lock.fileno()
            original=os.fstat
            def fixture(n):
                info=original(n)
                return SimpleNamespace(st_mode=info.st_mode,st_uid=0,st_nlink=1) if n==fd else info
            with patch.object(priv,'_control',fd),patch.object(os,'fstat',fixture),patch('reach.threading.Thread.start'):
                crash(case,h,fd)
    print('KILL55=PASS 6 real process deaths, synthetic network and file owner')
