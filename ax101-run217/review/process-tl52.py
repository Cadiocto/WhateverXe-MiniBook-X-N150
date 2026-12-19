"""Forced child termination at durable handover boundaries. Linux model only."""
from pathlib import Path
import os,signal,sys,tempfile
from unittest.mock import patch
src=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(src/'tests'),str(src/'app')]
from test_rc5 import A,B,Bench,empty,port,manager

if not __debug__ or os.geteuid()==0 or sys.platform!='linux':
    sys.exit('Use an unprivileged Linux test host')
for case in ('accepted_drop','accepted_start','revoked','manual','expired','another_boot'):
    with tempfile.TemporaryDirectory() as h,patch('reach.threading.Thread.start'):
        b=Bench(h)
        b.c.settings.set('auto',False)
        b.c.settings.set('external',False)
        b.c.boot='a'*12
        b.c.record(0,b.s,True,True)
        def boundary(name,**kw):
            if name=='wpa':
                if case=='accepted_start':
                    return dict(rc=16,stage='guard')
                assert b.steps==['drop']
                os.kill(os.getpid(),signal.SIGKILL)
            if name=='status' and b.steps==['drop','cache','start']:
                os.kill(os.getpid(),signal.SIGKILL)
            return b.call(name,**kw)
        pid=os.fork()
        if pid==0:
            try:
                b.c.call=boundary
                b.run('join',B)
            finally:
                os._exit(3)
        _,st=os.waitpid(pid,0)
        assert os.WIFSIGNALED(st) and os.WTERMSIG(st)==signal.SIGKILL
        # The parent reconstructs the model's radio, never a proof record.
        b.s=port(A,1) if case=='accepted_start' else empty(port(A,1))
        if case=='revoked': b.c.settings.profile(A,(False,0))
        if case=='manual': b.p.manual(True)
        if case=='expired': b.tick(91)
        b.c.close()
        b.new()
        b.c.boot=('b' if case=='another_boot' else 'a')*12
        b.c.prefs['refresh']=False
        assert not b.c.prefs['auto'] and not b.c.prefs['switch']
        for _ in range(5):
            b.run()
            b.tick(5)
        assert b.steps==(['cache','start','ACK'] if case=='accepted_drop' else []),(case,b.steps)
        assert manager.ready(b.c.sample(0))==(case in ('accepted_drop','accepted_start'))
        assert not b.ops('wpa') and not b.ops('open') and not b.ops('renew')
        print('KILL52',case,'post_restart',b.steps,'PASS')
        b.c.close()
print('PROCESS52=PASS 6 SIGKILL boundaries and controls')
