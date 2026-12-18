"""Comparable decode segments. No time sampling or automatic acceptance."""
from fractions import Fraction
from pathlib import Path
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run006'))
from metrics import segment, require, counter


def rate(pair):
    require(type(pair) is list and len(pair)==2 and all(counter(n) and n>0 for n in pair),
            'rational frequency')
    return Fraction(*pair)


def compare(control, trial):
    require(type(control) is dict and type(trial) is dict,'pair')
    for key in ('source','logical_cpus','codec','profile','client','clip_sha256','offset_us',
                'fps','refresh','geometry','power','composition','client_version'):
        require(key in control and key in trial and control[key]==trial[key],'mismatch '+key)
    require(control.get('backend')=='software' and trial.get('backend')=='vaapi','backends')
    require(control['codec'] in ('H264','HEVC','VP9','AV1') and
            control['client'] in ('player','browser'),'scope')
    require(control['geometry']==[1920,1200] and counter(control['offset_us']),'interval')
    require(all(type(control[k]) is str and control[k].strip()
                for k in ('profile','client_version','power','composition','clip_sha256')) and
            re.fullmatch('[a-f0-9]{64}',control['clip_sha256']),'identity')
    fps, refresh = rate(control['fps']), rate(control['refresh'])
    require(rate(trial['fps'])==fps and rate(trial['refresh'])==refresh and
            counter(trial['offset_us']),'invalid trial metadata')
    left, right = segment(control), segment(trial)
    require(left['kind']==right['kind']=='video' and left['wall_us']==right['wall_us']
            and left['total']==right['total'],'different measurement windows')
    return dict(source=control['source'],codec=control['codec'],client=control['client'],
                cpu_machine_delta_pp=right['cpu_machine_percent']-left['cpu_machine_percent'],
                control=left,trial=right,source_above_scanout=fps>refresh,
                vblanks_per_source_frame=str(refresh/fps),acceleration='UNVERIFIED')
