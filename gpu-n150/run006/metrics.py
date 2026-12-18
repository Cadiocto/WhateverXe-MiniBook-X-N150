"""Offline reduction of one uninterrupted segment. No device or process access."""
import json
from pathlib import Path
import sys


def require(value, label):
    if not value:
        raise ValueError(label)


def counter(x):
    return type(x) is int and 0<=x<1<<64


def pairs(rows,n):
    require(type(rows) is list and len(rows)>=2,'at least two samples')
    require(all(type(row) is list and len(row)==n and all(map(counter,row)) for row in rows),
            'unsigned counters')
    for before,after in zip(rows,rows[1:]):
        require(all(a>=b for a,b in zip(after,before)),'counter reset or wrap')
        yield tuple(a-b for a,b in zip(after,before))


def segment(data):
    require(type(data) is dict and data.get('source') in ('synthetic','measurement'),'source')
    require(data.get('continuous') is True,'split at seek, modeset or reset')
    cpus=data['logical_cpus']
    require(counter(cpus) and cpus>0,'number of CPUs')
    # Monotonic wall and cumulative CPU time for the identical process set.
    totals=list(pairs(data['cpu_us'],2))
    require(all(dt>0 for dt,_ in totals),'non-increasing wall clock')
    duration=sum(dt for dt,_ in totals)
    cpu=sum(dc for _,dc in totals)
    out=dict(source=data['source'],kind=data['kind'],wall_us=duration,
             cpu_one_core_percent=cpu*100/duration,cpu_machine_percent=cpu*100/(duration*cpus))
    if data['kind']=='ui':
        require(data.get('every_vblank') is True,'cadence not specified')
        deltas=list(pairs(data['present'],2))
        require(all(dt>0 and ticks>0 for dt,ticks in deltas),'repeated UST or MSC')
        elapsed=sorted(dt for dt,_ in deltas)
        ticks=sum(d for _,d in deltas)
        lost=ticks-len(elapsed)
        out.update(intervals=len(elapsed),missed_updates=lost,missed_percent=lost*100/ticks,
                   interval_us={f'p{q}':elapsed[(len(elapsed)*q+99)//100-1]
                                for q in (50,95,99)})
    elif data['kind']=='video':
        samples=data['video']
        deltas=list(pairs(samples,3))
        require(all(d<=t and c<=t for t,d,c in samples),'invalid absolute video counts')
        require(all(d<=t and c<=t for t,d,c in deltas),'invalid video deltas')
        total,dropped,corrupt=map(sum,zip(*deltas))
        require(total>0,'no video frames')
        out.update(total=total,dropped=dropped,corrupt=corrupt,dropped_percent=dropped*100/total)
    else:
        raise ValueError('unknown stream type')
    return out


if __name__=='__main__':
    print(json.dumps(segment(json.loads(Path(sys.argv[1]).read_text())),sort_keys=True,indent=2))
