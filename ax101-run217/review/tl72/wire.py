"""Model queue + JSON + actual priv.main admission, stopping before opening the lock."""
import sys,os,io,json
from pathlib import Path
from unittest.mock import patch
assert os.geteuid() and __debug__ and sys.platform=='linux'
app=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(Path(sys.argv[2]).resolve()))
from boot64 import cold,dispatch,A,B,C,row,live,priv,controller,survey
assert all(Path(m.__file__).resolve().parent==app for m in (priv,controller))
class Admission(Exception):pass
def endpoint(action,msg,allow):
    raw=(json.dumps(msg,separators=(',',':'),ensure_ascii=True).encode()+b'\n'
         if msg.get('watch') else json.dumps(msg).encode())
    def lock(path,*args):
        assert path=='/var/run/ax101-control.lock'
        raise Admission
    # No real UID or process changes. The worker waits during this synchronous call.
    with patch.object(priv.os,'getuid',return_value=0),patch.object(priv.os,'geteuid',return_value=0), \
         patch.object(priv.os,'chdir'),patch.object(priv.os,'umask'),patch.object(priv.os,'open',lock), \
         patch.object(priv.resource,'setrlimit'),patch('signal.alarm'),patch.object(sys,'argv',['helper',action]), \
         patch.object(sys,'stdin',io.TextIOWrapper(io.BytesIO(raw))):
        try:
            rc=priv.main()
        except Admission:
            assert allow,(action,len(raw))
        else:
            assert not allow and rc==2,(action,len(raw),rc)
    return json.loads(raw)
for disabled in (False,True):
    for delay in (.3,None):
        with cold(A,addr='?',delay=delay) as b:
            orig=b.now
            def flags(*args):
                s=orig(*args)
                s.update(object_persistent='U--',object_current='U----' if s['ip'] else '-----',duplicate_flag=False)
                if s.get('survey',{}).get('disabled'):s['running']=False
                if 'drop' in b.steps and ('start' not in b.steps or
                        b.steps[::-1].index('drop')<b.steps[::-1].index('start')):
                    s.update(config='disabled' if disabled else 'dhcp',object_state='disabled' if disabled else 'down',client_attached=False,
                             duplicate_flag=False,object_current='-----',addr_form='unspecified')
                return s
            b.now=flags
            calls=b.c.call
            controls=[]
            def validate(n,**kw):
                if n=='scan':return calls(n,**kw)
                msg=(kw if n in ('radio_off','radio_on','leave') or n=='status' and not b.c.joining
                     else dict(kw,watch=True))
                payload=endpoint(n,msg,True)
                if n in ('drain','renew','fresh'):
                    endpoint(n,{k:v for k,v in msg.items() if k not in
                            {'client_stamp','lease_stamp','empty_proof','boot_ticket'}},False)
                    controls.append(n)
                return calls(n,**payload)
            b.c.call=validate
            dispatch(b,'poll')
            assert live(b,A) and b.steps.count('drop')==int(delay is None)
            for dst in (B,C,A):
                survey(b)
                dispatch(b,'join',dst)
                assert live(b,dst),(b.steps,b.events[-1][0],b.calls)
            dispatch(b,'renew')
            assert 'renew' in b.steps and controls.count('drain')==3+int(delay is None)
            assert controls.count('fresh')==4+int(delay is None) and controls.count('renew')==1
            if disabled:
                for mode in ('leave','power_off'):
                    survey(b)
                    b.aps[:]=[dict(row(B if mode=='leave' else A),psk=True)]
                    p=len(b.steps)
                    dispatch(b,mode)
                    b.tick(3)
                    if mode=='leave':
                        dispatch(b,'scan')
                        dispatch(b,'join',B)
                        assert live(b,B),b.steps
                    else:
                        dispatch(b,'power_on')
                        assert live(b,A),b.steps
                    assert all(b.steps[p:].count(x)==1 for x in ('drop','wpa','start','ACK'))
            print('WIRE PASS',disabled,delay,'unsigned rejected',len(controls),b.steps)
endpoint('dhcp',{},False)
endpoint('wpa',dict(field='z'*1024),False)
print('WIRE72=PASS')
