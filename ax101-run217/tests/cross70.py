"""Cross-version checkpoints and adverse reads, Linux unprivileged, synthetic peer only."""
import os,sys,json,shutil,tempfile,threading,contextlib
from pathlib import Path
from unittest.mock import patch
assert os.geteuid() and __debug__ and sys.platform=='linux'
test=Path(__file__).resolve().parent
sys.path.insert(0,str(test))
app=Path(sys.argv[1]).resolve()
mode,home=sys.argv[2:4]
home=Path(home)
from boot64 import (cold,dispatch,live,storage,manager,desktop,priv,controller,axio,telemetry,
                    test_rc5,A,B,C,D,row,settle,check,survey,request,scene,port)
from journey60 import label
from paths60 import reopen
for m in (manager,desktop,priv,controller,axio,telemetry,storage):
    assert Path(m.__file__).resolve().parent==app,(m.__name__,m.__file__)
def isolate(event,args):
    if event in ('subprocess.Popen','os.system','os.exec','os.posix_spawn','socket.connect','socket.getaddrinfo'):
        raise AssertionError('external call')
sys.addaudithook(isolate)
def note(case,**kw):
    print(json.dumps(dict(case=case,version=axio.V.split()[0],level='model',**kw),sort_keys=True),flush=True)
def stop(b):
    b.c.close()
    if b.c.thread.is_alive():b.c.thread.join(4)
    assert not b.c.thread.is_alive()
def switch_home(b):
    stop(b)
    b.p=storage.Profiles(home)
    b.home=home
    b.new()
    b.c.boot='c'*12
    b.c.visible=False
    assert b.c.prefs['auto'] and not b.c.prefs['switch'] and not b.c.guard_error
    for n in (A,B,C):assert b.p.get(n)=='1'*64
    assert not b.p.granted([row(D)])
def frozen(b):
    s=desktop.Settings(b.p).values
    return dict(auto=s['auto'],enabled=s['enabled'],switch=s['switch'],manual=b.p.manual())

def disabled_read(a):
    s=dict(a)
    if s.get('rcs',{}).get('dhcp')==2 and s.get('epoch'):
        s.update(config='disabled',object_kind='dhcp',object_state='disabled',
                 object_name='iwx0/v4',object_persistent='U--',object_current='-----',
                 addr_form='unspecified',client_attached=False,duplicate_flag=False,carrier=True)
    return s
def first():
    # Keep one private directory through exit, MATE, another application version and boot.
    with cold(A,addr='?',auto=False,delay=None) as b:
        m=b.c
        for i in range(2):
            b.tick(12)
            dispatch(b,'scan')
        assert not b.ops('wpa') and not frozen(b)['auto']
        original=b.now
        def read(*a):
            s=original(*a)
            s.update(object_persistent='U--')
            if 'drop' in b.steps and 'start' not in b.steps:
                s=disabled_read(s)
                n=s['net']
                wifi='iwx0:connected:'+n[0]+':'+n[1].replace(':',r'\:')+':wpa:excellent:54'
                s.update(axio.decode(wifi,'iwx0/v4:dhcp:disabled:?','','','disabled','1-1-1-2412'))
                s.update(object_persistent='U--',object_current='-----')
            return s
        b.now=read
        dispatch(b,'preference','auto',True)
        dispatch(b,'poll')
        assert frozen(b)['auto'] and b.steps[:2]==['wpa','drop'],b.steps
        if mode=='old':
            assert not live(b,A)
        else:
            assert live(b,A) and b.steps.count('start')==1
            assert len([1 for k,v in b.logs if k=='policy' and not v['auto']])>=2
        # A true refusal, including on an otherwise healthy lease.
        prev=m.call
        def refuse(n,**kw):
            if n=='radio_off':return dict(rc=16,stage='guard')
            return prev(n,**kw)
        m.call=refuse
        dispatch(b,'power_off')
        assert m.off_failed and not m.power_confirmed and not frozen(b)['enabled']
        if mode!='old':
            assert m.aps and m.stale and m.scan_time is not None
            assert any(k=='command' and v.get('phase')=='refused' for k,v in b.logs)
        stop(b)
        shutil.copytree(b.home,home)
        note('boot-A',steps=b.steps,disk=frozen(b),screen=b.events[-1][0])
def second():
    with cold(B,addr='?',delay=.45) as b:
        switch_home(b)
        assert not b.c.prefs['enabled']
        dispatch(b,'poll')
        assert b.c.power_confirmed and b.steps==['radio_off'],b.steps
        reopen(b,False)
        b.c.boot='c'*12
        dispatch(b,'poll')
        assert b.c.power_confirmed and b.steps==['radio_off']
        b.aps[:]=[row(D,'excellent'),dict(row(A,'excellent'),psk=True),dict(row(B,'good',5),psk=True)]
        orig=b.now
        before=b.c.call
        count=0
        def read(*a):
            nonlocal count
            s=orig(*a)
            if s.get('net')==B and count<2:
                count+=1
                gap=axio.decode('iwx0:disconnected:::::','iwx0/v4:dhcp:inaccessible:?',
                                'iwx0 INIT_REBOOT 2 0 0','','disabled','1-1-36-5180')
                return dict(gap,rcs={'dhcp':0})
            return s
        b.now=read
        def alternate(n,**kw):
            save=b.s.copy()
            r=before(n,**kw)
            if n in ('radio_off','radio_on') and not b.s['epoch']:
                b.s.update(dhcp_sent=2,dhcp_recv=0,dhcp_bad=0)
            if n=='wpa' and kw['net']==A and len(b.ops('wpa'))==1:
                b.s=save
                b.s.update(mlme=1,parked=True,mgt_expired=2,mgt_resent=1)
                b.ack_at=None
                b.tick(14.25)
            return r
        b.c.call=alternate
        dispatch(b,'power_on')
        for _ in range(10):
            if live(b,B):break
            b.tick(2)
            dispatch(b,'poll')
        assert live(b,B) and count==2 and b.ops('wpa')==[A,B],(b.steps,b.events[-1][0],count)
        assert not b.ops('open') and len(b.ops('radio_off'))==1 and frozen(b)['enabled']
        dispatch(b,'renew')
        assert b.events[-1][0]=='renewed'
        dispatch(b,'leave')
        assert b.p.manual()
        b.tick(4)
        dispatch(b,'scan')
        dispatch(b,'join',B)
        assert live(b,B) and not b.p.manual() and not frozen(b)['switch']
        note('boot-B',steps=b.steps,disk=frozen(b),screen=b.events[-1][0],gaps=count)
def matrix():
    for fail in ('none','lost_reply','guard','changed'):
        with cold(A,addr='?',delay=None) as b:
            b.c.settings.set('auto',False)
            dispatch(b,'scan')
            original=b.now
            send=b.c.call
            def read(*a):
                s=disabled_read(original(*a))
                if s['config']=='disabled' and fail=='changed':s['managed']=True
                return s
            b.now=read
            b.s=port(A,1)
            b.s=test_rc5.empty(b.s)
            b.boot_phase=None
            def call(n,**kw):
                if n=='radio_off' and fail=='guard':return dict(rc=16,stage='guard')
                r=send(n,**kw)
                if n=='radio_off' and fail=='lost_reply':return dict(rc=124)
                return r
            b.c.call=call
            dispatch(b,'power_off')
            assert b.c.power_confirmed==(fail in ('none','lost_reply')),(b.steps,b.events[-1][0])
            assert not frozen(b)['enabled'] and not any(k in b.steps for k in ('drop','start','renew'))
            if fail=='guard':assert b.c.aps and b.c.stale
            dispatch(b,'power_on')
            b.tick(80)
            dispatch(b,'poll')
            assert frozen(b)['enabled'] and b.steps.count('radio_off')==int(fail in ('none','lost_reply'))
            assert not b.ops('wpa') and not b.ops('renew')
            note('power-'+fail,disk=frozen(b),steps=b.steps,screen=b.events[-1][0])
    for overlaps in (False,True):
        with scene(worker=True) as b,patch.object(test_rc5,'C',D if overlaps else C):
            b.c.visible=False
            b.c.watch.probe=lambda s:request(b,s,fault)
            for dst,fault in zip([B,A,C,B,C,A],['ok','dns','both','web','redirect','ok']):
                b.c.settings.set('external',False)
                src=b.s['net']
                prev=b.sample()
                survey(b)
                i=len(b.steps)
                dispatch(b,'join',dst)
                s=b.sample()
                assert live(b,dst) and s['epoch']==prev['epoch']+1 and s['ack_id']!=prev['ack_id']
                assert (s['address']==prev['address'])==(overlaps or C not in (src,dst))
                assert b.steps[i:]==['drop','wpa','cache','start','ACK']
                b.c.settings.set('external',True)
                dispatch(b,'poll')
                settle(b)
                web=check(b,dst,s,fault)
                assert live(b,dst) and not b.ops('open') and not frozen(b)['switch']
                note('walk',src=label(src),dst=label(dst),overlap=overlaps,steps=b.steps[i:],
                     same=s['address']==prev['address'],associated=s['port_valid'],ip=s['ip'],
                     route=s['route'],lease=s['lease'],screen=b.events[-1][0],disk=frozen(b),web=web)
    with cold(A,addr='?',delay=None) as b:
        before=b.now
        old=b.c.call
        got=[]
        def observation(*a):
            s=before(*a)
            s['object_persistent']='U--'
            if 'drop' in b.steps and 'start' not in b.steps:return disabled_read(s)
            return s
        b.now=observation
        def guard(n,**kw):
            if n=='fresh' and kw.get('stopped'):
                got.append((kw,b.now()))
                # No authority from the payload alone. Current OS facts are mandatory.
                for field,value in (('managed',True),('duplicate_flag',True),('client_attached',None),
                    ('agent_id','changed'),('epoch',2),('config','static'),('other_default',True),
                    ('object_persistent','---'),('object_name','iwx0/extra'),('tentative',True)):
                    with patch.object(priv,'snapshot',return_value=dict(b.now(),**{field:value})):
                        r=priv.perform('fresh',kw,lambda *a:(_ for _ in ()).throw(AssertionError('OS mutation')))
                    assert r['rc'] and r['stage']=='guard',field
                assert not priv.scoped(b.now(),{}).get('own_drop')
                tampered=list(kw['stopped'])
                tampered[-1]='0'*64
                assert not priv.scoped(b.now(),dict(stopped=tampered)).get('own_drop')
            return old(n,**kw)
        b.c.call=guard
        dispatch(b,'poll')
        assert len(got)==1 and live(b,A),(b.steps,b.events[-1][0])
        kw,s=got[0]
        assert not priv.scoped(s,kw).get('own_drop')
        note('drop-guard',steps=b.steps,negative=13)
    with tempfile.TemporaryDirectory() as td:
        log=telemetry.Journal(Path(td)/'logs',boot=('f'*12,0))
        assert log('candidate',subject=A,op=1,phase='selected')
        assert log('sample',state=dict(port(A,1),config='conflict',object_state='duplicate'))
        data=(Path(td)/'logs/events').read_text()
        assert all(t not in data for t in (A[0],A[1],'192.0.2.17'))
        c,d=map(json.loads,data.splitlines())
        assert not set(c).intersection(('associated','radio_gate','local_ready','ip_issue'))
        assert d['radio_gate']=='conflict' and d['ip_issue']=='duplicate' and d['associated']
        note('journal',candidate=c['security'],real=d['ip_issue'])
if mode in ('old','new'):first()
elif mode=='second':second()
elif mode=='matrix':matrix()
else:raise AssertionError()
