"""120 model journeys via an AP with unfinished DHCP. No external I/O."""
import itertools, tempfile
from collections import Counter
from unittest.mock import patch
from test_tl53 import Pending
from test_rc5 import A,B,C,port,manager
from telemetry import path_state

expect=dict(ok='internet',arp='gateway_down',web='partial',nss='dns_down',
            wan='unreachable',vpn='other_route')
states=['SELECTING','REQUESTING','PRE_BOUND','no_gateway','bad_gateway']
def move(i,h,a,b,c):
    m=Pending(h)
    m.s=port(a,1)
    m.c.record(0,m.s,True,True)
    m.c.last_radio=a
    m.c.settings.set('auto',i%3!=0)
    m.c.settings.set('external',True)
    m.c.settings.set('refresh',True)
    m.delay=9999
    m.run('join',b)
    assert m.events[-1][0]=='dhcp_timeout' and m.s['net']==b
    phase=states[i%5]
    if phase.endswith('gateway'):
        m.ack_at=None
        m.s=port(b,2)
        m.s.update(ack_match=False,ack_address_match=True)
        if phase=='no_gateway':m.s.update(route=False,gateway='',gateways=[])
        else:m.s.update(gateway='192.0.2.9',gateways=['192.0.2.9'])
    else:
        m.s.update(lease=phase,tentative=phase=='PRE_BOUND')
    if i%4 in (2,3):
        m.tick(185)
        m.run()
        assert m.ops('scan')
    m.run('scan')
    assert m.steps==['drop','wpa','cache','start']
    m.delay=(0,.4,1.3)[i%3]
    target=c if i%2 else a
    m.run('join',target)
    assert m.events[-1][0]=='ready',(i,phase,m.steps,m.events[-1][0])
    assert m.s['net']==target and m.s['epoch']==3 and manager.ready(m.events[-1][1])
    assert m.steps==['drop','wpa','cache','start']*2+['ACK']
    assert m.c.watch.status=='checking' and not m.c.prefs['switch']
    fault=list(expect)[i%len(expect)]
    m.access=fault
    obs=m.check()
    assert obs['probe']==expect[fault]
    assert (path_state(m.c.sample(0),obs)['external']=='internet')==(fault=='ok')
    m.access='ok'
    assert m.check()['probe']=='internet' and m.c.watch.status=='internet'
    assert len(m.steps)==9 and m.ops('wpa')==[b,target]
    assert not any(m.ops(k) for k in ('open','radio_off','radio_on','renew'))
    m.c.close()
    print('JOURNEY55',i,''.join('ABC'[[A,B,C].index(n)] for n in (a,b,target)),phase,fault,'verified')
    return phase,fault

assert __debug__
phases=Counter()
faults=Counter()
with patch('reach.threading.Thread.start'):
    for idx,order in enumerate(itertools.permutations((A,B,C))):
        for j in range(20):
            with tempfile.TemporaryDirectory() as h:
                p,f=move(j+20*idx,h,*order)
                phases[p]+=1
                faults[f]+=1
assert set(phases.values())=={24} and set(faults.values())=={20}
print('MIXED55=PASS 120 via unfinished DHCP, return=60 third=60 late=60 verified=120')
