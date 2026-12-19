"""Model interruptions at the radio boundary and after genuine local TLS I/O."""
import pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from boot64 import *
from traffic62 import step
from journey57 import expected
from paths60 import away
import threading
def after_loss(b,dst):
    for _ in range(8):
        if live(b,dst):break
        b.tick(2)
        dispatch(b,'poll')
    ready(b,dst)
    enabled(b)
    settle(b)
    check(b,dst,b.sample(),'ok')
    assert b.p.get(C)=='1'*64 and M[1] not in b.p.all()
    b.c.settings.set('external',False)
    b.aps[:]=[row(D,'excellent'),dict(row(M,'excellent'),psk=True),row(dst,'weak')]
    b.tick(30)
    dispatch(b,'scan')
    assert b.c.source=='umac' and b.c.fresh(M)
    dispatch(b,'poll')
    assert live(b,dst) and not b.ops('open') and not b.ops('radio_off')

def loss(fetch):
    for dst,retain,early in itertools.product((A,B),(True,False),(True,False)):
        with cold(C,delay=None if early else .3) as b:
            if early:
                pause=b.c.pause
                def before(d):
                    pause(d)
                    if b.s.get('net')==C and b.t>=17:
                        assert (b.c.pending_lease or {}).get('boot_bound')
                        assert 'ACK' not in b.steps
                        b.lose(retain,dst,poll=False)
                b.c.pause=before
                dispatch(b,'poll')
                assert not live(b,C)
            else:
                boot(b,C)
                enabled(b)
                settle(b)
                check(b,C,b.sample(),'ok')
                fetch()
                b.c.settings.set('external',False)
                b.lose(retain,dst,poll=False)
            b.s.update(ip=False,address='',ack_match=False,gateway='',gateways=[],route=False,onlink=False)
            after_loss(b,dst)
            assert b.steps.count('drop')==int(retain) and b.steps.count('wpa')==2
            assert b.steps[-4:]==['wpa','cache','start','ACK']
            print('AP64',label(dst),retain,early,b.steps,fetch(),flush=True)
def switch(fetch):
    for src,dst in itertools.permutations([A,B,C],2):
        for mode in ('click','retain','free'):
            with cold(src) as b:
                boot(b,src)
                step(b,dst,fetch,choice=mode)
                step(b,src,fetch)
                assert b.steps.count('wpa')==3
                print('RETURN64',label(src),label(dst),mode,'PASS',flush=True)
def external():
    for fault in ('wan','dns','nss','both','web','redirect','tls','rx','vpn'):
        with cold() as b:
            boot(b)
            b.fault=fault
            enabled(b)
            for cycle in range(3):
                settle(b)
                s=b.sample()
                e=b.c.watch.status
                assert b.c.watch.details['probe']==expected[fault]
                if cycle<2 and expected[fault]=='unreachable':assert e=='temporary'
                else:check(b,A,s,fault)
                assert live(b,A) and b.steps==['wpa','ACK']
                b.tick(46)
                dispatch(b,'poll')
            settle(b)
            print('WAN64',fault,e,'PASS',flush=True)
def power():
    for mode in ('during','failure','success','retained','conflict'):
        with cold() as b:
            m=b.c
            if mode=='retained':boot(b)
            prev=m.call
            if mode=='during':
                entered=threading.Event()
                leave=threading.Event()
            if mode=='conflict':
                real=b.now
                b.now=lambda *a:dict(real(*a),config='conflict')
            def call(n,**kw):
                if n=='wpa' and mode=='during':
                    entered.set()
                    assert leave.wait(5)
                    return dict(rc=17,stage='guard')
                if n=='radio_off' and mode=='failure':
                    b.steps.append('off_failed')
                    return dict(rc=16)
                return prev(n,**kw)
            m.call=call
            if mode=='during':
                assert m.submit('poll')
                m.thread.start()
                assert entered.wait(4)
                assert m.submit('power_off')
                leave.set()
                with m.cv:assert m.cv.wait_for(lambda:m.active is None and m.pending is None,timeout=5)
            else:dispatch(b,'power_off')
            assert not desktop.Settings(b.p).values['enabled']
            failed=mode in ('failure','conflict')
            assert m.power_confirmed!=failed
            if mode=='retained':
                assert b.steps[-2:]==['drop','radio_off']
            else:assert not set(b.steps)&{'wpa','open','cache','drop','start','renew'}
            orig=b.steps[:]
            for i in range(15):
                b.tick(2)
                dispatch(b,'poll')
            assert b.steps==orig and sum(k=='power_failed' for k,s,e in b.events)==int(failed)
            if mode=='conflict':b.now=real
            if mode in ('failure','success'):
                m.call=prev
                if mode=='success':
                    reopen(b)
                    assert not b.c.prefs['enabled'] and not b.ops('wpa')
                dispatch(b,'power_on')
                ready(b,A)
                assert desktop.Settings(b.p).values['enabled']
            print('POWER64',mode,b.steps,'PASS',flush=True)
def consent():
    for allow in (False,True):
        with cold() as b:
            boot(b)
            b.tick(5)
            dispatch(b,'scan')
            dispatch(b,'join_open',D,allow)
            assert live(b,D)
            if allow:
                dispatch(b,'profile',D,False,4)
            assert not b.p.granted([row(D)])
            reopen(b)
            away(b,B)
            if allow:
                # TL60 requires refusal after revocation while its client persists.
                assert not live(b,B) and b.events[-1][0]=='client_unknown' and b.ops('open')==[D]
                b.s=test_rc5.port(None,b.s['epoch'])
                for _ in range(8):
                    b.tick(5)
                    dispatch(b,'poll')
                    if live(b,B):break
            after_loss_open=live(b,B)
            assert after_loss_open and b.ops('open')==[D] and not b.p.granted([row(D)]),(b.steps,b.events[-1][0],b.calls[-4:])
            print('OPEN64',allow,b.steps,'PASS',flush=True)
if __name__=='__main__':
    assert __debug__ and sys.platform=='linux' and os.geteuid()
    power()
    consent()
    external()
    with endpoint() as fetch:
        loss(fetch)
        switch(fetch)
    print('SERIES64=PASS',flush=True)
