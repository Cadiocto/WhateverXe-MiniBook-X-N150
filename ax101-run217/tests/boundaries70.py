"""One injected boundary per case. No external peers."""
from pathlib import Path
import sys,os,json
from unittest.mock import patch
assert os.geteuid() and __debug__
sys.path.insert(0,str(Path(__file__).resolve().parent))
from boot64 import (cold,A,B,axio,priv,controller,manager,storage,telemetry,dispatch,live,desktop)
def restrict(event,args):
    if event in ('os.system','os.exec','subprocess.Popen','socket.connect','socket.getaddrinfo'):
        raise AssertionError('external call')
sys.addaudithook(restrict)
count=0
def emit(case,**kw):
    global count
    print(json.dumps(dict(case=case,level='model',**kw),sort_keys=True),flush=True)
    count+=1
def gap(when,kind):
    with cold(A,addr='?',delay=.65) as b:
        orig=b.now
        send=b.c.call
        sent=arm=False
        def read(*a):
            nonlocal sent
            s=orig(*a)
            if not arm or sent or not s.get('net'):return s
            sent=True
            s.update(abi=False,present=False)
            if kind=='missing':
                s.pop('agent_id',None)
                s.pop('client_attached',None)
            if kind=='agent':s.update(agent_id='different')
            if kind=='static':s.update(config='static')
            if kind=='managed':s.update(managed=True)
            if kind=='counter':s.update(dhcp_sent=0)
            if kind=='dup':s.update(duplicate_flag=True)
            if kind=='generation':s.update(epoch=2)
            if kind=='timeout':b.tick(31)
            return s
        def call(n,**kw):
            nonlocal arm
            if when=='helper' and n=='fresh':arm=True
            r=send(n,**kw)
            if when=='worker' and n=='wpa':arm=True
            return r
        b.now=read
        b.c.call=call
        dispatch(b,'poll')
        assert sent and len(b.ops('wpa'))==1
        assert not any(b.ops(x) for x in ('open','renew','radio_on','radio_off'))
        assert not set(b.steps).intersection(('drop','start'))
        assert live(b,A)==(kind=='missing'),(when,kind,b.steps,b.events[-1][0])
        emit(when+'-'+kind,screen=b.events[-1][0],steps=b.steps,ready=live(b,A))
def drop(interrupt):
    with cold(A,addr='?',delay=None) as b:
        orig=b.now
        call=b.c.call
        completed=False
        def read(*a):
            s=orig(*a)
            s.update(object_persistent='U--')
            if 'drop' in b.steps and 'start' not in b.steps:
                s.update(config='disabled',object_state='disabled',client_attached=False,
                         duplicate_flag=False,object_current='-----',addr_form='unspecified')
            return s
        b.now=read
        def boundary(n,**kw):
            nonlocal completed
            r=call(n,**kw)
            if n=='drain' and not r['rc']:
                completed=True
                if interrupt=='policy':b.c.revision+=1
                if interrupt=='off':assert b.c.submit('power_off')
                if interrupt=='close':b.c.close()
                if interrupt=='reply':return dict(rc=124,stage='helper')
                if interrupt=='boot':b.c.boot='e'*12
            return r
        b.c.call=boundary
        dispatch(b,'poll')
        assert completed and 'start' not in b.steps and b.steps.count('drop')==1,(interrupt,b.steps)
        if interrupt=='off':
            assert not desktop.Settings(b.p).values['enabled'] and b.c.power_confirmed
        else:
            assert not b.ops('radio_off') and not b.ops('radio_on')
            b.c.close()
            b.c.thread.join(4)
            assert not b.c.thread.is_alive()
            b.p=storage.Profiles(b.home)
            b.new()
            b.c.boot='d'*12
            dispatch(b,'poll')
            assert b.steps==['wpa','drop'] and not live(b,A)
        emit('cancel-'+interrupt,screen=b.events[-1][0],steps=b.steps)
def cli():
    for cur,persist in [('-----','U--'),('U----','---')]:
        s=axio.decode('iwx0:disconnected:::::','iwx0/v4:dhcp:disabled:?:'+cur+':'+persist,
                      '','','disabled','1-0-0-0')
        assert s['config']=='disabled' and s['object_current']==cur and s['object_persistent']==persist
        assert not manager.safe(s) and not axio.usable(s)
        emit('flags-'+cur,gate=axio.admission(s))
    for fault in ('managed','abi','unknown','static','duplicate','second'):
        with cold(A) as b:
            s=b.now()
            if fault=='managed':s.update(managed=True)
            if fault=='abi':s.update(abi=False,present=False)
            if fault=='duplicate':s.update(duplicate_flag=True)
            if fault in ('unknown','static','second'):s.update(config='conflict' if fault=='second' else fault)
            def denied(*a):raise AssertionError('radio or address mutation')
            with patch.object(priv,'snapshot',return_value=s):
                for command in ('radio_off','radio_on'):
                    assert priv.perform(command,{},denied,denied)['rc']
            emit('protect-'+fault,steps=[])
if __name__=='__main__':
    for w in ('worker','helper'):
        for k in ('missing','agent','static','managed','counter','dup','generation','timeout'):
            gap(w,k)
    for k in ('policy','off','close','reply','boot'):drop(k)
    cli()
    print(json.dumps(dict(passed=count)))
