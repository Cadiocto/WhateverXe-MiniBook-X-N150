"""SIGKILL on real worker boundaries with synthetic device persistence."""
import sys,pathlib,os,json,tempfile,signal,time,types
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from boot66 import flow,dispatch,poll,A,B,C,D,row,priv,controller,storage,live

def trial(variant,receipt=False):
    departed=variant.startswith('depart')
    with flow(C,ack=None,carrier=4 if departed else 0,busy=1,rejected=(0,)) as b:
        m=b.c
        path=b.home/'device.fixture'
        pid=os.fork()
        if pid==0:
            try:
                def cut():
                    path.write_text(json.dumps((b.s,b.t,b.revision,b.steps,b.zero)))
                    os.kill(os.getpid(),signal.SIGKILL)
                invoke=m.call
                def boundary(n,**data):
                    r=invoke(n,**data)
                    if n=='fresh' and (variant=='busy' or variant=='exchanged' and r['rc']==0):
                        cut()
                    return r
                m.call=boundary
                pause=m.pause
                def drop(d):
                    pause(d)
                    if departed and b.zero is not None and b.t-b.zero>=.5 and b.s.get('net'):
                        b.lose(True,B,poll=False)
                m.pause=drop
                orig=storage.save_guard
                def save(folder,proof):
                    result=orig(folder,proof)
                    if (departed and proof.get('departure') or not departed and proof.get('boot_bound')):cut()
                    return result
                with patch.object(controller,'save_guard',save),patch.object(storage,'save_guard',save):
                    dispatch(b,'poll')
            finally:os._exit(5)
        status=os.waitpid(pid,0)[1]
        assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGKILL,variant
        b.s,b.t,b.revision,actions,b.zero=json.loads(path.read_text())
        assert actions==['wpa'],actions
        # TL66 lost replies remain non-authoritative without the TL74 record.
        if variant in ('busy','exchanged'):
            assert isinstance(priv.pause_record(),dict)
            if not receipt:
                priv.pause_record([])
                assert not priv.pause_record()
        m.close()
        if departed:b.aps[:]=[row(D,'excellent'),row(B)]
        b.p=storage.Profiles(b.home)
        if variant=='revoked':b.p.forget(C)
        if variant in ('other','depart_agent'):b.client='other'
        m=b.new()
        m.boot=('a' if variant=='reboot' else 'd')*12
        if not departed and variant!='nak_only':b.ack_at=b.t+2
        if variant=='depart_tamper':
            m.pending_lease['client']['stamp']='f'*64
        clock=types.SimpleNamespace(monotonic_ns=(lambda:time.monotonic_ns()+31_000_000_000)
                                     if variant=='depart_expired' else time.monotonic_ns,
                                     monotonic=time.monotonic,sleep=time.sleep)
        with patch.object(priv,'time',clock):
            poll(b,32)
        assert not m.prefs['switch'] and not b.ops('open') and not b.ops('radio_off')
        if variant=='depart':
            assert live(b,B) and b.steps==['drop','wpa','cache','start','ACK'],(variant,b.steps)
        else:
            assert live(b,C)==(receipt or variant=='written'),(variant,b.steps)
            assert not set(b.steps)&{'drop','renew','cache','start','wpa'},(variant,b.steps)
        print('RESUME74' if receipt else 'KILL66',variant,actions,'then',b.steps,'PASS',flush=True)

if __name__=='__main__':
    assert __debug__ and sys.platform=='linux' and os.geteuid()
    cases=('busy','exchanged','written','reboot','revoked','other','nak_only',
                    'depart','depart_tamper','depart_agent','depart_expired')
    for variant,receipt in [(s,False) for s in cases]+[('busy',True),('exchanged',True)]:
        with tempfile.TemporaryFile() as lock:
            fd=lock.fileno()
            real=os.fstat
            def fixture(n):
                info=real(n)
                return types.SimpleNamespace(st_mode=info.st_mode,st_uid=0,st_nlink=1) if n==fd else info
            with patch.object(priv,'_control',fd),patch.object(os,'fstat',fixture):trial(variant,receipt)
    print('PROCESS66=PASS 11')
