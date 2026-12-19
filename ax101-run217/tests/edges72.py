"""Non-privileged, synthetic peer. Real queue, files, Controller and helper decisions."""
from pathlib import Path
from unittest.mock import patch
import contextlib,os,sys,json,tempfile
assert __debug__ and sys.flags.isolated and os.geteuid() and sys.platform=='linux'
sys.path.insert(0,str(Path(__file__).parent.resolve()))
app=Path(sys.argv[1]).resolve()
from boot64 import cold,dispatch,live,priv,controller,manager,axio,A,B,D,row,survey,port
from paths60 import reopen
assert all(Path(m.__file__).resolve().parent==app for m in (priv,controller,manager,axio))
def isolate(event,args):
    if event in ('subprocess.Popen','os.system','os.exec','os.posix_spawn','socket.connect','socket.getaddrinfo'):
        raise AssertionError('external call')
sys.addaudithook(isolate)
cases=[]
@contextlib.contextmanager
def rig(name):
    with cold(A,addr='?',delay=.3) as b:
        dispatch(b,'poll')
        assert live(b,A)
        survey(b)
        b.aps[:]=[dict(row(B,'excellent',5),psk=True),row(D)]
        raw=b.now
        p=len(b.steps)
        b.steps72=lambda:b.steps[p:]
        b.delay=.3
        b.pending72=[]
        b.interfere={}
        b.lag=0
        b.form='disabled'
        def now(*args):
            s=raw(*args)
            if s['survey'].get('disabled'):s['running']=False
            s.update(object_persistent='U--',object_current='U----' if s['ip'] else '-----')
            if b.steps72().count('drop')<=b.steps72().count('start'):return s
            if b.pending72:
                item=b.pending72.pop(0)
                if item=='gap':return dict(present=False,abi=False,net=None)
                if item=='old':s=b.old72.copy()
                elif item in ('auth','port'):
                    s=port(None,b.old72['epoch']+int(item=='port'))
                    s.update(mlme=4 if item=='port' else 2,parked=False,running=True,
                             stops=b.old72['stops']+1)
                else:b.form=item
            s.update(config='disabled' if b.form=='disabled' else 'dhcp',object_state=b.form,
                     object_kind='dhcp',object_name='iwx0/v4',object_current='-----',
                     object_persistent='U--',client_attached=bool(b.lag),duplicate_flag=False,
                     addr_form='unspecified',address='',ip=False,route=False,gateway='',gateways=[],
                     ack_id='',lease='UNKNOWN',rcs={'dhcp':2})
            if b.lag:b.lag-=1
            s.update(b.interfere)
            return s
        b.now=now
        previous=b.c.call
        b.hook=lambda n,v,r:r
        def call(n,**kw):
            if n=='wpa':b.old72=now()
            raw=json.dumps(dict(kw,watch=True),separators=(',',':'),ensure_ascii=True).encode()+b'\n'
            assert len(raw)<=1024
            if n=='wpa' and getattr(b,'reject',False):return dict(rc=17,stage='guard')
            return b.hook(n,kw,previous(n,**json.loads(raw)))
        b.c.call=call
        yield b
        assert 'open' not in b.steps72() and 'renew' not in b.steps72() and not b.c.prefs['switch']
        assert name not in cases
        cases.append(name)
        print(json.dumps(dict(case=name,steps=b.steps72(),level='model',passed=True),sort_keys=True),flush=True)

def exchange(b):
    steps=b.steps72()
    assert live(b,B) and all(steps.count(k)==1 for k in ('drop','wpa','start','ACK')),(steps,b.events[-1][0])
    assert steps.index('drop')<steps.index('wpa')<steps.index('start')<steps.index('ACK')
def untouched(b):
    assert not set(b.steps72()).intersection(('start','ACK','cache','renew')),b.steps72()

for form in ('disabled','down'):
    for order in (['old','old','gap','auth','port','port'],['auth','down','disabled']):
        with rig(form+'-'+','.join(order)) as b:
            b.form=form
            def inject(n,v,r):
                if n=='wpa':b.pending72.extend(order)
                if n=='status' and r.get('state',{}).get('drop_wait'):
                    assert not r['state'].get('own_drop')
                return r
            b.hook=inject
            dispatch(b,'join',B)
            assert not b.pending72,(b.steps72(),b.pending72)
            exchange(b)
    with rig('delayed-IFF-'+form) as b:
        b.form=form
        b.lag=2
        dispatch(b,'join',B)
        exchange(b)

conflicts={'flags':dict(object_persistent='---'),'current':dict(object_current='-u---'),
    'static':dict(config='static',object_kind='static'),'second-v4':dict(config='conflict'),
    'dad':dict(tentative=True),'duplicate':dict(duplicate_flag=True),'new-client':dict(client_attached=True),
    'owner':dict(agent_id='other'),'nwam':dict(managed=True),'route':dict(other_default=True),
    'epoch':dict(epoch=90),'address':dict(address='192.0.2.135'),'gone':dict(config='missing',object_kind='missing')}
for mode in ('switch','leave'):
    for defect,fields in conflicts.items():
        with rig(mode+'-'+defect) as b:
            if mode=='switch':
                def change(n,v,r):
                    if n=='wpa':b.interfere=fields
                    if n=='status' and b.interfere:b.interfere={}
                    return r
                b.hook=change
                dispatch(b,'join',B)
                assert b.steps72().count('wpa')==1
            else:
                dispatch(b,'leave')
                assert priv.pause_record()
                b.interfere=fields
                assert not b.call('status')['state'].get('resume_key')
                b.interfere={}
                assert not priv.pause_record(),defect
                b.tick(3)
                dispatch(b,'scan')
                dispatch(b,'join',B)
                assert 'wpa' not in b.steps72()
            untouched(b)
for defect in ('timeout','receipt-expired','wrong-target','new-boot','new-key','revoked','lost-response','lost-drop','busy'):
    with rig(defect) as b:
        def change(n,v,r):
            if n=='drain' and defect=='lost-drop':return dict(rc=124)
            if n=='wpa':
                if defect=='timeout':b.pending72=['auth']*160
                if defect=='receipt-expired':r['stopped'][1]-=31_000_000_000
                if defect=='wrong-target':b.s=port(A,b.s['epoch'])
                if defect=='new-boot':b.c.boot='b'*12
                if defect=='new-key':b.p.save(B,'8'*64)
                if defect=='revoked':b.p.forget(B)
                if defect=='lost-response':return dict(rc=124)
                if defect=='busy':b.interfere=dict(client_busy=True)
            return r
        b.hook=change
        t=b.t
        dispatch(b,'join',B)
        untouched(b)
        assert b.steps72().count('drop')==1 and b.steps72().count('wpa')==int(defect!='lost-drop')
        if defect=='timeout':assert 15<=b.t-t<=17,(t,b.t)
for mode in ('leave','power_off'):
    for manual in (True,False):
        with rig('restart-'+mode+'-'+str(manual)) as b:
            if manual:dispatch(b,'preference','auto',False)
            dispatch(b,mode)
            assert priv.pause_record()
            b.tick(86400)
            reopen(b)
            assert b.c.prefs['auto'] is not manual
            untouched(b)
            if mode=='power_off':
                assert b.c.power_confirmed and 'radio_on' not in b.steps72()
                dispatch(b,'power_on')
            else:assert b.p.manual()
            if manual or mode=='leave':
                untouched(b)
                b.tick(3)
                dispatch(b,'scan')
                dispatch(b,'join',B)
            exchange(b)
            assert not priv.pause_record()
with rig('different-boot') as b:
    dispatch(b,'leave')
    reopen(b,live=False)
    b.c.boot='a'*12
    b.tick(3)
    dispatch(b,'scan')
    dispatch(b,'join',B)
    untouched(b)
    assert 'wpa' not in b.steps72()
with rig('WPA-rejected-reselect') as b:
    dispatch(b,'leave')
    b.tick(3)
    dispatch(b,'scan')
    b.reject=True
    dispatch(b,'join',B)
    untouched(b)
    b.reject=False
    b.tick(3)
    dispatch(b,'scan')
    dispatch(b,'join',B)
    exchange(b)
with rig('fresh-reread') as b:
    prev=b.c.call
    def guard(n,**kw):
        if n=='fresh':b.interfere={'client_attached':True}
        return prev(n,**kw)
    b.c.call=guard
    dispatch(b,'join',B)
    untouched(b)
    assert b.interfere
# Use a private test inode. Simulate only its root ownership, leave the
# original fstat for everything else. Close and reopen between helper calls.
with tempfile.TemporaryDirectory() as td:
    import types
    real=os.fstat
    def owner(fd):
        st=real(fd)
        if fd!=priv._control:return st
        return types.SimpleNamespace(st_mode=st.st_mode,st_uid=0,st_nlink=st.st_nlink)
    for torn in (False,True):
        path=Path(td)/str(torn)
        with patch.object(priv,'_control',None),patch.object(priv.os,'fstat',owner):
            try:
                priv._control=os.open(path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600)
                with rig('helper-reopen-'+str(torn)) as b:
                    dispatch(b,'leave')
                    assert priv.pause_record()
                    before=path.read_bytes()
                    assert len(before)>34 and all(v.encode() not in before for v in (A[0],A[1],'1'*64))
                    os.close(priv._control)
                    priv._control=os.open(path,os.O_RDWR)
                    if torn:os.ftruncate(priv._control,len(before)-7)
                    b.tick(3600)
                    dispatch(b,'scan')
                    dispatch(b,'join',B)
                    if torn:
                        untouched(b)
                        assert 'wpa' not in b.steps72()
                    else:
                        exchange(b)
                        assert len(path.read_bytes())==34 and path.read_bytes()[2:34]!=before[2:34]
            finally:
                os.close(priv._control)

for action in ('radio_off','leave'):
    with rig('lost-reply-'+action) as b:
        def lost(n,v,r):
            if n==action and not r['rc']:return dict(rc=124)
            return r
        b.hook=lost
        dispatch(b,'power_off' if action=='radio_off' else action)
        b.tick(4)
        dispatch(b,'poll')
        untouched(b)
        if action=='radio_off':
            assert b.c.power_confirmed
            dispatch(b,'power_on')
        else:
            assert b.p.manual()
            dispatch(b,'scan')
            dispatch(b,'join',B)
        exchange(b)
        assert b.steps72().count(action)==1
for action in ('radio_off','leave','wpa'):
    for same in (True,False):
        with rig('ioctl-refused-'+action+'-'+str(same)) as b:
            original=priv.perform
            def reject(n,v,run,prop,*args):
                return original(n,v,run,(lambda *a:16) if n==action else prop,*args)
            with patch.object(priv,'perform',reject):
                if action=='wpa':dispatch(b,'join',B)
                else:dispatch(b,'power_off' if action=='radio_off' else action)
            if action=='wpa':
                assert live(b,A) and b.events[-1][0]=='source_restored'
                assert b.steps72()==['drop','cache','start','ACK']
            else:
                untouched(b)
                assert b.c.off_failed if action=='radio_off' else b.p.manual()
            b.tick(4)
            dst=A if same else B
            b.aps[:]=[dict(row(dst),psk=True)]
            if action=='radio_off':
                dispatch(b,'power_on')
                if not same:untouched(b)
            if action!='radio_off' or not same:
                b.tick(3)
                dispatch(b,'scan')
                if action!='wpa' or not same:dispatch(b,'join',dst)
            count=1+int(action=='wpa' and not same)
            assert all(b.steps72().count(k)==count for k in ('drop','start','ACK')),b.steps72()
            assert live(b,dst) and 'radio_on' not in b.steps72(),(b.steps72(),b.events[-1][0])
            if action!='wpa':
                assert b.steps72()==['drop','wpa','cache','start','ACK']
                assert b.s['epoch']==2
for fault in ('addr','nwam','routes'):
    for path in ('switch','leave'):
        with rig('partial-'+path+'-'+fault) as b:
            missing=dict(rcs={'dhcp':2,fault:124})
            if fault=='addr':
                missing.update(config='unknown',object_kind='missing',object_persistent=None,
                    object_name=None,object_current=None,object_state='missing',client_attached=None)
            elif fault=='nwam':missing.update(managed=True)
            if path=='leave':
                dispatch(b,'leave')
                b.interfere=missing
                assert not b.call('status')['state'].get('resume_key')
                b.interfere={}
                b.tick(4)
                dispatch(b,'scan')
            def interfere(n,v,r):
                if n=='wpa' and path=='switch':b.interfere=missing
                elif n=='status' and b.interfere:
                    assert r['state'].get('drop_wait') and not r['state'].get('own_drop')
                    b.interfere={}
                return r
            b.hook=interfere
            dispatch(b,'join',B)
            exchange(b)
print(json.dumps(dict(passed=len(cases),total=len(cases)),sort_keys=True))
