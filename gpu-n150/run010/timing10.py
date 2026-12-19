"""Offline screening for constant frame rate, no attribution of GPU activity."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run007'))
from playback import compare,require,counter,rate


def measure(row,summary):
    samples=row['frame_us']
    require(type(samples) is list and all(map(counter,samples)) and
            len(samples)==summary['total']+1 and samples[0]==0 and
            samples[-1]==summary['wall_us'],'one sample per completed frame with origin')
    dt=sorted(b-a for a,b in zip(samples,samples[1:]))
    require(dt[0]>0,'time reset')
    stats={'p'+str(q):dt[(len(dt)*q+99)//100-1] for q in (50,95,99)}
    period=1000000/rate(row['fps'])
    require(abs(period*len(dt)-summary['wall_us'])<period,'window vs source rate')
    return dict(interval_us=stats,over_period=sum(t>period for t in dt),
                source_period_us=str(period),tail_within_period=stats['p99']<=period)


def screen(control,trial):
    base=compare(control,trial)
    for k in ('bit_depth','pixel_format','stream_sha256','settings_sha256'):
        require(k in control and k in trial and control[k]==trial[k],'comparison '+k)
    for row in control,trial:
        require(type(row['bit_depth']) is int and
                (row['bit_depth'],row['pixel_format']) in ((8,'NV12'),(10,'P010')),'pixel format')
        for k in ('settings_sha256','stream_sha256'):
            v=row[k]
            require(type(v) is str and len(v)==64 and set(v)<=set('0123456789abcdef'),k)
    a=measure(control,base['control'])
    b=measure(trial,base['trial'])
    # Frame completion is distinct from scanout. A repeated vblank is not a dropped frame.
    clean=not (base['trial']['dropped'] or base['trial']['corrupt'])
    return dict(comparison=base,control=a,trial=b,clean=clean,
                cpu_lower=base['cpu_machine_delta_pp']<0,
                presentation='SEPARATE' if base['source_above_scanout'] else 'REVIEW',
                gpu_execution='UNVERIFIED')
