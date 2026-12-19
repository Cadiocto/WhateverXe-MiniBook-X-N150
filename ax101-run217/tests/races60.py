"""Real worker arbitration and cancellation, mock I/O held at a boundary."""
import threading,sys,pathlib,itertools
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from paths60 import scene,enter,A,B,C,D,M,dispatch,manager,row,lost
def race(source,stage,kind):
    with scene(worker=True,auto=False) as b:
        if source==C:b.c.settings.profile(C,(False,0))
        enter(b,source)
        b.tick(181)
        if kind=='flag':
            lost(b,B)
            b.s.update(client_attached=True)
            b.aps[:]=[row(A),row(B),row(D)]
        dispatch(b,'scan')
        m=b.c
        gate=threading.Event()
        resume=threading.Event()
        prev=m.call
        if kind=='disabled':
            # Paired control for the original fixture: it always reports
            # 1-0-0-0 in a detached state, even in disabled mode.
            from tl57_paths import axio
            read=b.now
            def acknowledged(*args):
                s=read(*args)
                if s.get('survey',{}).get('disabled'):
                    obs=axio.decode('iwx0:disconnected:::::','iwx0/v4:dhcp:down:0.0.0.0/0',
                                    '','','disabled','0-0-0-0')
                    s.update(running=obs['running'])
                return s
            b.now=acknowledged
        def call(name,**kw):
            if name==stage and not gate.is_set():
                gate.set()
                assert resume.wait(4)
            return prev(name,**kw)
        m.call=call
        n=len(b.steps)
        assert m.submit('join',B)
        try:
            assert gate.wait(3)
            assert not m.submit('check') and not m.submit('renew') and not m.submit('scan')
            assert not m.submit('join',B)
            if kind in ('off','disabled'):assert m.submit('power_off')
            else:assert m.submit('join',A)
            index=len(b.events)
        finally:resume.set()
        with m.cv:assert m.cv.wait_for(lambda:m.active is None and m.pending is None,5)
        s=b.sample()
        print('RACE60',('Cprime' if source==M else 'C' if source==C else 'D'),stage,kind,
            b.steps[n:],m.seq,b.events[-1][0],bool(s.get('net')==A and manager.ready(s)),flush=True)
        assert not any(key=='failure' and val.get('exc') for key,val in b.logs)
        assert not any(k=='ready' and state.get('net')==B for k,state,e in b.events[index:])
        assert not set(b.steps[n:])&{'open','renew','radio_on'}
        if kind in ('off','disabled'):
            assert not m.prefs['enabled'] and b.steps[-1]=='radio_off'
            assert m.power_confirmed==(kind=='disabled')
            assert b.events[-1][0]==('disabled' if kind=='disabled' else 'power_failed')
        else:
            assert s['net']==A and manager.ready(s)
            assert b.steps[n:].count('drop')<=1+int(stage=='fresh')
            assert b.steps[n:].count('start')<=1+int(stage=='fresh')
        assert not m.prefs['switch'] and not m.prefs['auto']
assert __debug__
for case in itertools.product((C,D,M),('drain','wpa','fresh'),('new','off','flag','disabled')):
    race(*case)
print('RACES60=PASS 36')
