"""Fresh process using only the supplied installed synthetic app and home."""
import sys,os
from pathlib import Path
assert os.geteuid()!=0 and __debug__
lib,home,version,phase=sys.argv[1:]
sys.path.insert(0,lib)
import axio,storage,manager,desktop,priv
assert axio.V.startswith(version+' ') and Path(axio.__file__).parent==Path(lib)
p=storage.Profiles(Path(home))
a=['Profile64','02:00:00:00:00:63','wpa']
o=['Portal64','02:00:00:00:00:64','none']
pmk='b'*64
if phase=='seed':
    p.save(a,pmk)
    st=desktop.Settings(p)
    st.profile(a,(True,6))
    st.profile(o,(False,2))
    st.set('enabled',False)
    st.set('auto',True)
    st.set('switch',False)
    st.set('external',True)
    p.manual(False)
    m=manager.Manager(p,lambda *a:None,lambda *a,**kw:None,lambda *a,**kw:None)
    m.boot='d'*12
    s=dict(net=a,epoch=1,started_ns=104,stops=1,fw_faults=0,lease_id='model')
    m.client_receipt(s,dict(spent=True))(dict(client_stamp=priv.client_stamp(s,'model',True),agent_id='model'))
    m.close()
m=manager.Manager(p,lambda *a:None,lambda *a,**kw:None,lambda *a,**kw:None)
assert p.get(a)==pmk and not m.prefs['enabled'] and not m.prefs['switch']
assert m.prefs['auto'] and m.prefs['external'] and not p.manual()
assert m.settings.profile(a)==(True,6) and m.settings.profile(o)==(False,2)
assert not p.granted([dict(net=o,signal='excellent')])
assert not m.guard_error and m.pending_lease['client']['stamp']
assert m.pending_lease['issued'] and not storage.same_run(m.pending_lease,dict(net=a,epoch=1,started_ns=104),'f'*12)
m.close()
print('PROFILE64',version,phase,'OFF policy private profile old receipt rejected on new boot PASS')
