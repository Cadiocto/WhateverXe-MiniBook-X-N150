"""Real worker, private lock and SIGKILL. Radio/DHCP persist only in the model."""
import sys,pathlib,signal,tempfile
from types import SimpleNamespace
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from boot64 import *
import threading
def run(stage,receipt=False):
    with cold(delay=1,cache=stage=='cached') as b:
        m=b.c
        target=b.home/'device.fixture'
        pid=os.fork()
        if pid==0:
            try:
                def cut(at):
                    if at==stage:
                        target.write_text(json.dumps((b.s,b.t,b.revision,b.steps)))
                        os.kill(os.getpid(),signal.SIGKILL)
                prev=m.call
                def boundary(n,**kw):
                    r=prev(n,**kw)
                    if n=='wpa':cut('wpa')
                    if n=='radio_off':cut('off')
                    if n=='fresh':cut('bind')
                    return r
                m.call=boundary
                save=storage.save_guard
                def persist(folder,proof):
                    result=save(folder,proof)
                    if proof.get('cached_ack'):cut('cached')
                    if proof.get('boot_bound'):
                        for at in ('written','late','boot','foreign','silence'):cut(at)
                    if proof.get('confirmed'):cut('confirmed')
                    return result
                with patch.object(controller,'save_guard',persist),patch.object(storage,'save_guard',persist):
                    if stage in ('off','pending'):
                        if stage=='pending':
                            m.submit('power_off')
                            cut(stage)
                        dispatch(b,'power_off')
                    if stage=='revoke':
                        m.settings.profile(D,(True,1))
                        with m.policy_lock:
                            m.submit('profile',D,False,1)
                            cut(stage)
                    dispatch(b,'poll')
                    cut('idle')
            finally:os._exit(5)
        status=os.waitpid(pid,0)[1]
        assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGKILL,stage
        b.s,b.t,b.revision,actions=json.loads(target.read_text())
        # TL64 tested a lost reply *without* a recoverable helper record.
        # Keep that denial, then separately verify TL74 with the record.
        if stage in ('wpa','bind'):
            assert isinstance(priv.pause_record(),dict)
            if not receipt:
                priv.pause_record([])
                assert not priv.pause_record()
        m.close()
        b.p=storage.Profiles(b.home)
        m=b.new()
        m.boot=('e' if stage=='boot' else 'd')*12
        if stage=='foreign':b.client='other'
        if stage=='revoke':
            assert not m.prefs['auto'] and not b.p.granted([row(D)])
        else:assert m.prefs['auto']
        if stage in ('off','pending'):
            assert not m.prefs['enabled']
        elif stage=='idle':
            # Real policy files, a different boot, no old receipt authority.
            m.boot='f'*12
            b.s=port(None,0)
            b.s.update(running=True,dhcp_sent=2,dhcp_recv=0)
        elif stage in ('written','boot','foreign','bind','wpa'):b.reply()
        elif stage=='late':b.ack_at=b.t+6
        elif stage=='cached':
            # Incrementing counters alone cannot turn the observed cached
            # transaction into a fresh BOUND.
            b.s.update(dhcp_recv=1)
        for _ in range(13):
            b.tick(2)
            dispatch(b,'poll')
        good=live(b,A)
        assert bool(good)==(receipt or stage in ('written','confirmed','idle','late','silence')),(stage,good,b.steps)
        if stage=='silence':assert b.steps==['drop','cache','start','ACK']
        elif stage=='idle':assert b.steps==['wpa','ACK']
        else:assert not set(b.steps)&{'drop','cache','start','wpa','open','renew'}
        if stage in ('off','pending'):
            assert not m.prefs['enabled']
            dispatch(b,'power_on')
            ready(b,A)
        print('RESUME74' if receipt else 'KILL64',stage,actions,'then',b.steps,'local_before_on',bool(good),'PASS',flush=True)
if __name__=='__main__':
    assert __debug__ and sys.platform=='linux' and not os.geteuid()==0
    cases=('revoke','off','pending','wpa','bind','written','confirmed','boot','foreign','idle','late','silence','cached')
    for stage,receipt in [(s,False) for s in cases]+[('wpa',True),('bind',True)]:
        with tempfile.TemporaryFile() as lock:
            fd=lock.fileno()
            real=os.fstat
            def fixture(n):
                info=real(n)
                return SimpleNamespace(st_mode=info.st_mode,st_uid=0,st_nlink=1) if n==fd else info
            with patch.object(priv,'_control',fd),patch.object(os,'fstat',fixture):run(stage,receipt)
    print('PROCESS64=PASS',len(cases))
