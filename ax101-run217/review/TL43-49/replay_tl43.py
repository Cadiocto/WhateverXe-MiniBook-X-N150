"""Reproduce the observed RC4-TL42 decision path offline. No external traffic.
Run with: /usr/bin/python3 -B replay_tl43.py /path/to/ax101-run217 [--baseline]
Use the original test tree beside the shipped app. No GTK display is needed.
"""
from pathlib import Path
import sys,json,hashlib
from unittest.mock import patch,Mock
from contextlib import ExitStack
base=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(base/'tests'),str(base/'app')]
import reach
from test_rc2 import live
BASELINE='--baseline' in sys.argv
if BASELINE:
    assert hashlib.sha256(Path(reach.__file__).read_bytes()).hexdigest()=='708a12a4b5ed6a9c61b53f5399c297a73541f1d126fc4e8ea40121f7b0de3f50'
state=live(epoch=4,port_valid=True,dns_match=False,lease_dns=['192.0.2.1'])
def case(label,pair=('internet','unknown'),nss=True,web=True,other=False):
    stages=[]
    def record(name,value):
        def fn(*args,**kw):
            stages.append(name)
            return value
        return fn
    def system(h):
        stages.append('NSS:'+h)
        return '8.8.8.8' if nss else None
    def tls(s,h,ip):
        stages.append('HTTPS:'+h)
        return ('internet' if web else 'unreachable') if h==reach.WEB else pair[reach.HOSTS.index(h)]
    with ExitStack() as stack:
        stack.enter_context(patch.object(reach.sys,'platform','sunos5'))
        for key,value in dict(servers=lambda:['192.0.2.10','192.0.2.11'],
            command=lambda *a,**k:(0,''),resolve=lambda *a:'8.8.8.8',system=system,
            tls=tls, route=record('route','other_route' if other else 'iwx'),
            connect=Mock(side_effect=AssertionError('network disabled'))).items():
            stack.enter_context(patch.object(reach,key,value))
        d=reach.check(state)
    print(label,json.dumps(d,sort_keys=True),','.join(stages))
    return d,stages
results=[case('mixed-web-ok'),case('mixed-nss-down',nss=False),case('mixed-web-down',web=False),case('mixed-other-route',other=True)]
if BASELINE:
    assert all(x[0]==results[0][0] and x[0]['probe']=='partial' and not x[0]['nss_ok'] and not x[0]['web_ok'] for x in results)
    assert all(not any(s.startswith(('NSS:','route','HTTPS:'+reach.WEB)) for s in x[1]) for x in results)
    print('REPRODUCED: positive, failed NSS, failed web and other route collapse to exactly one result, no desktop measurement')
controls=[case('positive-control',('internet','internet')),case('negative-nss',('internet','internet'),False),
          case('negative-web',('internet','internet'),True,False),case('negative-route',('internet','internet'),other=True)]
assert controls[0][0]['probe']=='internet'
assert all(x[0]['probe']!='internet' for x in controls[1:])
assert all(x[0]['probe']!='internet' for x in results[1:])
if not BASELINE:
    assert any(s.startswith('NSS:') for s in results[0][1]),'System DNS not tested for mixed results'
    assert any(s.startswith('HTTPS:'+reach.WEB) for s in results[0][1]),'Ordinary website not tested'
    assert all(x[0]!=results[0][0] for x in results[1:]),'Distinct evidence required'
print('CONTROLS PASS')
