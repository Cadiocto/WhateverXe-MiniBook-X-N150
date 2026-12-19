"""The same decisions on both sides of the TL42 / RC5 boundary, no radios."""
import sys, tempfile, hashlib
from pathlib import Path
from unittest.mock import patch, Mock
root=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(root/'tests'),str(root/'app')]
from fixtures import Sim, A, B
from test_rc2 import live
import reach
old='--baseline' in sys.argv
assert __debug__
if old:
    assert hashlib.sha256(Path(reach.__file__).read_bytes()).hexdigest()=='708a12a4b5ed6a9c61b53f5399c297a73541f1d126fc4e8ea40121f7b0de3f50'
s=live(A,port_valid=True,gateways=['192.0.2.1'],ack_id='x')
def check(name,good):
    print(name,'pass' if good else 'observed failure')
    assert good!=old, name

with tempfile.TemporaryDirectory() as d:
    b=Sim(d)
    m=b.c
    m.scanning=True
    m.active=('poll',())
    m.submit('check')
    check('click_accepted_in_scan',m.pending==('check',()))
    check('fw_identity',reach.identity(s)!=reach.identity(dict(s,fw_version='changed')))
    check('stops_identity',reach.identity(s)!=reach.identity(dict(s,stops=1)))
    m.close()
with tempfile.TemporaryDirectory() as d:
    b=Sim(d)
    b.s=s.copy()
    m=b.c
    m.record(m.seq,b.s,True,True)
    m.prefs.update(external=False,refresh=False)
    m.aps=b.aps
    m.scan_time=0
    m.stale=False
    def backend(name,**kw):
        r=b.call(name,**kw)
        if name=='wpa':
            b.s=live(B,epoch=2,port_valid=True,ack_id='y')
        if name=='drain':
            r['proof']='drained'
        return r
    m.call=backend
    b.run('join',B)
    assert b.ops('wpa')==[B] and b.events[-1][0]=='ready',b.muts()
    check('source_drained_before_wpa',b.muts()==['drain','wpa','fresh'])
    m.close()
with tempfile.TemporaryDirectory() as d:
    b=Sim(d)
    b.s=s.copy()
    m=b.c
    m.record(m.seq,b.s,True,True)
    m.prefs.update(external=True,refresh=False,switch=False)
    w=m.watch
    w.reset(reach.identity(s))
    for _ in range(3):
        b.tick(4)
        w.busy=True
        w.out.put((w.ticket,dict(probe='gateway_down',neighbour='incomplete',count=2,
            first='internet',last='unknown',gw_path='iwx',web_ok=0),b.t-.25))
        with patch('reach.threading.Thread.start'):
            w.tick(s,True,Mock())
            m.idle(m.seq,s)
    assert not b.ops('radio_off') and not b.ops('renew')
    check('guarded_local_action',b.muts()==['repair'])
    m.close()
with patch('reach.sys.platform','sunos5'),patch('reach.servers',return_value=['192.0.2.9']), \
        patch('reach.resolve',return_value='8.8.8.8'),patch('reach.system',return_value='8.8.8.8'), \
        patch('reach.route',return_value='iwx'),patch('reach.command',return_value=(0,'')), \
        patch('reach.tls',side_effect=lambda st,h,ip:'unknown' if h in reach.HOSTS else 'internet'), \
        patch('reach.connect',side_effect=AssertionError('unexpected transport')):
    r=reach.check(s)
    check('ordinary_both_services_failed',r['probe']=='internet')
print('RC5_CONTROL_PAIR=PASS', 'base' if old else 'candidate')
