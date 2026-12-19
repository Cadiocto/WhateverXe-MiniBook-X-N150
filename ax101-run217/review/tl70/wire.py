"""Model queue + JSON + actual priv.main admission, stopping before opening the lock."""
import sys,os,io,json
from pathlib import Path
from unittest.mock import patch
assert os.geteuid() and __debug__ and sys.platform=='linux'
app=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(Path(sys.argv[2]).resolve()))
from boot64 import cold,dispatch,A,B,C,live,priv,controller,survey
assert all(Path(m.__file__).resolve().parent==app for m in (priv,controller))
class Admission(Exception):pass
def endpoint(action,msg,allow):
    raw=json.dumps(msg,separators=(',',':'),ensure_ascii=True).encode()+b'\n'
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
                s['object_persistent']='U--'
                if disabled and b.steps.count('drop')>b.steps.count('start'):
                    s.update(config='disabled',object_state='disabled',client_attached=False,
                             duplicate_flag=False,object_current='-----',addr_form='unspecified')
                return s
            b.now=flags
            calls=b.c.call
            controls=[]
            def validate(n,**kw):
                if n in ('status','scan'):return calls(n,**kw)
                msg=dict(kw,watch=True)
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
                assert live(b,dst)
            dispatch(b,'renew')
            assert 'renew' in b.steps and controls.count('drain')==3+int(delay is None)
            assert controls.count('fresh')==4+int(delay is None) and controls.count('renew')==1
            print('WIRE PASS',disabled,delay,'unsigned rejected',len(controls),b.steps)
endpoint('dhcp',{},False)
endpoint('wpa',dict(field='z'*1024),False)
print('WIRE70=PASS')
