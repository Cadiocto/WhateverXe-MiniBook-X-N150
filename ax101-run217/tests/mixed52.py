"""Interleaved fixed-cost model. Never reset a failed path inside a repair test."""
import collections,statistics,tempfile
from unittest.mock import patch
from fixtures import A,B,C,manager
from test_rc5 import Bench

assert __debug__
names=[A,B,C]
def tag(net): return 'ABC'[names.index(net)]
def metrics(samples):
    if not samples:return 'none'
    v=sorted(samples)
    return 'n=%d median=%.3f p95=%.3f max=%.3f'%(len(v),statistics.median(v),v[(95*len(v)-1)//100],v[-1])

cases=['ok','arp','wan','web','nss','vpn','portal','stuck','external_return','ok']
wanted=dict(ok='internet',arp='gateway_down',wan='unreachable',web='partial',nss='dns_down',
            vpn='other_route',portal='portal_possible',stuck='gateway_down',external_return='unreachable')
stats=collections.Counter()
rows=collections.defaultdict(list)
with tempfile.TemporaryDirectory() as h,patch('reach.threading.Thread.start'):
    b=Bench(h)
    b.c.prefs.update(switch=False,auto=True,refresh=False,external=True)
    for i,net in enumerate([B,C,A,C,B,A]*20):
        # Each network has its own scripted conditions. The previous trial
        # ends at the logged verdict, before installing the next model input.
        case=cases[(i//6+i)%len(cases)]
        b.tick(125)
        b.stuck=case=='stuck'
        b.access={'stuck':'arp','external_return':'wan'}.get(case,case)
        b.delay=(0,.35,1.3)[(i+i//6)%3]
        b.c.scan_time=b.t
        before=len(b.steps)
        pair=tag(b.s['net'])+'-'+tag(net)
        t0=b.t
        b.run('join',net)
        t1=b.t
        assert b.events[-1][0]=='ready' and manager.ready(b.c.sample(0))
        assert b.s['net']==net and b.c.watch.status=='checking'
        assert b.steps[before:]==['drop','wpa','cache','start','ACK']
        first=b.check()['probe']
        assert first==wanted[case],(case,first)
        changed=False
        if first=='internet':
            end=first
            fate='initial'
        else:
            b.tick(3.2)
            assert b.check()['probe']==first
            if case=='external_return':
                assert b.access=='wan'
                b.access='ok'
                changed=True
            b.tick(1)
            end=b.check()['probe']
            if case=='arp':
                assert b.access=='ok' and not changed
                fate='after_action'
            elif changed:
                fate='external_return'
            else:
                assert end==first and end!='internet'
                fate='action_unverified' if case=='stuck' else 'persistent'
        actions=b.steps[before+5:]
        assert actions==(['invalidate'] if case in ('stuck','arp') else []),actions
        assert (end=='internet')==(fate in ('initial','external_return','after_action'))
        assert b.c.watch.status!='internet' or end=='internet'
        assert b.s['net']==net and b.c.prefs['switch'] is False
        elapsed=b.t-t0 if end=='internet' else None
        stats[fate]+=1
        rows[pair].append((case,t1-t0,elapsed,fate))
        print('MOVE',i+1,pair,case,'ip=%.3f'%(t1-t0),'first='+first,'end='+end,
              'actions='+str(len(actions)),'artificial='+str(int(changed)),
              'web='+('%.3f'%elapsed if elapsed is not None else 'unconfirmed'),fate)
    assert b.steps.count('invalidate')==24 and b.steps.count('wpa')==b.steps.count('start')==120
    assert not set(b.steps).intersection(('renew','radio_on','radio_off','open'))
    assert stats==dict(initial=24,after_action=12,external_return=12,persistent=60,action_unverified=12)
    assert len(rows)==6
    for pair,data in sorted(rows.items()):
        assert len(data)==20 and set(x[0] for x in data)==set(cases)
        print(pair,'ip',metrics([x[1] for x in data]),'web',metrics([x[2] for x in data if x[2] is not None]))
    for fate in sorted(stats):
        selected=[x for data in rows.values() for x in data if x[3]==fate]
        print(fate,'ip',metrics([x[1] for x in selected]),'web',metrics([x[2] for x in selected if x[2] is not None]))
    print('MIXED52=PASS switches=120 initial=24 actions=24 after_action=12 external_return=12 persistent=60 action_unverified=12')
    b.c.close()
