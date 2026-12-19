"""Independent TL cases. Run with python3 -B tl_005_006.py ROOT [--baseline].
ROOT is a local checkout, with gpu-n150/. The baseline requires the exact observed RUN011 failures.
By default, require the corrected outcomes. This script uses the project's Python models only.
"""
import json, sys, argparse
from fractions import Fraction
from pathlib import Path
if not __debug__: raise RuntimeError('Run without -O')
args=argparse.ArgumentParser()
args.add_argument('root',type=Path)
args.add_argument('--baseline',action='store_true')
o=args.parse_args()
p=o.root.resolve()/'gpu-n150'
sys.path[:0]=[str(p/f'run{k:03d}') for k in range(11,3,-1)]
from test_dsi11 import bound, agree, CHECKS, UP, DOWN, close, finish
from timing10 import measure

def scenario(owner,step,case):
    x,a,b=bound(owner)
    l=x.lease
    for _ in CHECKS: agree(x,x.observe())
    for k in (UP+DOWN)[:step]:agree(x,x.commit_delay(k))
    q=x.commit_delay((UP+DOWN)[step])
    if case=='adapter_cancel': x.cancel()
    elif case=='direct_stop': l.stop()
    before=(l.owner,l.hand.state,l.hand.journal.held,tuple(x.trace))
    accepted=True
    try:agree(x,q)
    except ValueError:accepted=False
    after=(l.owner,l.hand.state,l.hand.journal.held,tuple(x.trace))
    if case=='normal':
        assert accepted and len(after[3])==step+1
        x.cancel()
    else:
        assert before[:3]==after[:3]==('retained','retained',True)
    # A rejected request must also stay rejected on a retry.
    try:agree(x,q)
    except ValueError:pass
    else:raise AssertionError('duplicate acknowledgement')
    close(l,a,b)
    finish(l)
    assert l.owner=='restored in memory'
    return dict(owner=owner,step=step+1,code=q.value.code,case=case,
                accepted=accepted,trace_delta=len(after[3])-len(before[3]),restored=True)

rows=[scenario(owner,k,case) for owner in ('plane','composition')
      for k in range(len(UP+DOWN)) for case in ('normal','adapter_cancel','direct_stop')]
counts={k:sum(r['accepted'] for r in rows if r['case']==k) for k in ['normal','adapter_cancel','direct_stop']}
rates=[(24,1),(25,1),(30,1),(50,1),(60,1),(24000,1001),(30000,1001),(60000,1001)]
def observe(n,d,frames,case):
    P=Fraction(1000000*d,n)
    samples=[round(i*P) for i in range(frames+1)]
    if case in ('fast','slow'):
        sign=-1 if case=='fast' else 1
        samples=[t+sign*(i//20) for i,t in enumerate(samples)]
    if case=='first_early_recovered':
        samples=[0]+[v-max(0,10001-i) for i,v in enumerate(samples[1:],1)]
    got=measure({'fps':[n,d],'frame_us':samples},{'total':frames,'wall_us':samples[-1]})
    assert got['raw_interval_us']==[b-a for a,b in zip(samples,samples[1:])]
    # Absolute phase with one microsecond, independent of the window duration.
    e=[t*P.denominator-i*P.numerator for i,t in enumerate(samples)]
    maximum=max(map(abs,e))
    shortest=min(got['raw_interval_us'])
    expected=(maximum<=P.denominator and all(abs(v*P.denominator-P.numerator)<=P.denominator for v in got['raw_interval_us']))
    assert expected==(case=='ideal')
    return dict(rate=f'{n}/{d}',frames=frames,case=case,expected=expected,
                cadence_ok=got['cadence_ok'],early_peak_us=float(Fraction(-min(e),P.denominator)),
                shortest_interval_us=shortest,end_phase_us=float(Fraction(e[-1],P.denominator)),
                late_intervals=got['late_intervals'],late_phase_samples=got['late_phase_samples'])
checks=[observe(n,d,length,c) for n,d in rates for length in (120,36000) for c in ('ideal','slow','fast')]
checks.append(observe(25,1,12000,'first_early_recovered'))
miss=[r for r in checks if r['expected']!=r['cadence_ok']]
bad_dsi=[r for r in rows if r['accepted']!=(r['case']=='normal') or r['trace_delta']!=int(r['case']=='normal')]
print(json.dumps({'baseline':o.baseline,'TL-GPU-005':{'cases':len(rows),'accepted':counts,
                  'violations':len(bad_dsi),'observations':rows},
                  'TL-GPU-006':{'cases':len(checks),'violations':len(miss),'observations':checks}},indent=2))
if o.baseline:
    assert counts=={'normal':18,'adapter_cancel':0,'direct_stop':18} and len(bad_dsi)==18
    assert all(r['case']=='direct_stop' and r['trace_delta']==1 for r in bad_dsi)
    assert len(miss)==17 and all(r['case'] in ('fast','first_early_recovered') for r in miss)
else:
    assert not bad_dsi and not miss,(len(bad_dsi),len(miss))
