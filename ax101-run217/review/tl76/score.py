"""Evaluate the independent model data. Run with python3 -IB score.py baseline|candidate file.jsonl."""
from pathlib import Path
import collections,json,sys
if not __debug__ or len(sys.argv)!=3 or sys.argv[1] not in ('baseline','candidate'):
    raise SystemExit('Run python3 -IB score.py baseline|candidate file.jsonl')
base=sys.argv[1]=='baseline'
rows=[json.loads(line) for line in Path(sys.argv[2]).read_text().splitlines()]
pos={(kind,t) for t in (.7,14.2,16.5,20,23,25) for kind in ('new','cached')}
changes={'route_appears','route_vanishes','one_empty','one_full'}
pos.update((k,.7) for k in changes|{'no_route','read_addr','read_route','read_dhcp'})
ctrl={('new',31),('cached',31),('cached',10000)}
ctrl.update((k,22) for k in ('change_agent','edit_profile','counter_reset','duplicate'))
ctrl.update((k,.7) for k in ('route_agent','route_profile','route_duplicate','route_fresh'))
keys={(m,f,t) for m in ['auto','manual','pause'] for f,t in pos|ctrl}
assert len(rows)==len(keys)==93 and {(r['mode'],r['fault'],r['delay']) for r in rows}==keys
out=collections.Counter()
for r in rows:
    mode,f,t=r['mode'],r['fault'],r['delay']
    ops=r['steps']
    assert not r['early'] and ops.count('wpa')==1,r
    if (f,t) in ctrl:
        if f not in ('new','cached'):
            assert r['hit'],r
        if f=='route_fresh':
            assert ops==['wpa','cached','ack'] and r['live'] and not r['unconfirmed'] and not r['pause'],r
        else:
            assert not r['live'] and r['initial']!='ready' and r['unconfirmed'],r
            assert not set(ops).intersection({'drop','cache','start'}),r
            if mode=='pause':assert r['pause'],r
        out['controls']+=1
        continue
    if f.startswith('read_') or f=='one_empty':assert len(r['hit'])==1,r
    if base and (t>16 or f in changes):
        assert r['initial']!='ready' and not set(r['first_steps']).intersection({'drop','cache','start'}),r
        if t>16:
            assert r['initial']=='client_busy' and r['duration']==16 and r['phase']=='BOUND',r
            assert r['route'] and r['received']==int(f=='new'),r
            out['stalled_bind']+=1
        else:
            assert r['initial']==('backoff' if mode=='auto' else 'dhcp_timeout'),r
        if t>16 or mode=='pause':
            assert not r['live'] and r['unconfirmed'],r
            assert ops==['wpa','ack' if f=='new' else 'cached'],r
            if t<=16:out['stalled_route']+=1
            continue
        out['late']+=1
    else:
        assert r['initial']=='ready' and r['first_steps']==ops,r
        out['first']+=1
    assert r['live'] and not r['pause'] and not r['unconfirmed'] and r['switch'],r
    assert r['route'] and r['received']==1 and r['phase']=='BOUND',r
    assert ops==(['wpa','ack'] if f=='new' else ['wpa','cached','drop','cache','start','ack']),r
expect={'first':24,'late':8,'stalled_bind':24,'stalled_route':4,'controls':33} if base else {'first':60,'controls':33}
assert dict(out)==expect,out
print(sys.argv[1],json.dumps(out,sort_keys=True),'model only')
