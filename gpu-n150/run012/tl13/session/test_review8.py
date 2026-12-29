# SPDX-License-Identifier: MIT
"""Cross-check both archived Present runs using unmodified CI files."""
from copy import deepcopy
import csv
import json
from pathlib import Path
import runpy
import sys
import zipfile

if not __debug__:
    raise RuntimeError('run without -O')
HERE = Path(__file__).resolve().parent
r = runpy.run_path(str(HERE/'review.py'))
art = Path(sys.argv[1])


def samples(log, stage):
    # Reparse the raw CSV separately from review.py and TL12.
    start, stop = 'BEGIN '+stage+'.csv', 'END '+stage+'.csv'
    lines = log.splitlines()
    assert lines.count(start)==lines.count(stop)==1
    data = list(csv.DictReader(lines[lines.index(start)+1:lines.index(stop)]))
    assert len(data)==300 and all(d['mode']=='Copy' for d in data)
    assert [int(d['serial']) for d in data]==list(range(1,301))
    return data


def distribution(values):
    # Nearest rank, using the number of values discarded from the top.
    series = sorted(values,reverse=True)
    stats = {'minimum':series[-1],'maximum':series[0],'samples':len(series)}
    for q in (50,95,99):
        stats['p'+str(q)] = series[len(series)*(100-q)//100]
    return stats


def refused(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('unexpected acceptance by '+fn.__name__)


def test(run, number, ident):
    folder = art/str(run)
    path = folder/(str(ident)+'.zip')
    meta = json.loads((folder/'artifacts.json').read_bytes())
    result = r['analyze'](path)
    assert result==json.loads((HERE/f'timing{number}.json').read_bytes())
    assert result['run']==run and result['artifact']==ident
    assert result['gpu']==result['scanout']=='UNVERIFIED'
    with zipfile.ZipFile(path) as archive:
        log = archive.read('present.log').decode('ascii')
        if number==8:
            window = archive.read('window.log').decode('ascii')
            packages = archive.read('window-packages.txt')
            perf = result['separate_window']
            assert perf['early_idle']==perf['owner_idle']==perf['complete_copy']==12
            assert perf['pixels_after_present']==12*1200*1920
            assert perf['ust_gap_us'] is None
            refused(r['window8'],log,window,packages+b'x')
            refused(r['window8'],log+window,window,packages)
            refused(r['window8'],log[:-1],window,packages)
            for before,after in [('12 early','11 early'),('27648000 window','0 window'),
                                 ('12 Complete Copy','11 Complete Copy'),('llvmpipe','iris')]:
                changed = window.replace(before,after)
                assert changed!=window
                refused(r['window8'],log.replace(window,changed),changed,packages)
        else:
            assert 'separate_window' not in result
    t = result['timing']
    assert t['skip_events']==0 and t['frames']==300 and t['period_us']==40000
    left, right = samples(log,'client'), samples(log,'composite')
    for records, name in [(left,'input'),(right,'output')]:
        u = [int(x['ust_us']) for x in records]
        gaps = [u[j]-u[j-1] for j in range(1,len(u))]
        assert distribution(gaps)==t[name]['ust_gap_us']
        assert distribution([abs(v-40000) for v in gaps])==t[name]['abs_gap_minus_40000_us']
    assert distribution([int(b['complete_us'])-int(a['submit_us'])
        for a,b in zip(left,right,strict=True)])==t['client_submit_to_output_complete_us']
    # Clock origins are deliberately not mixed in deadline comparisons.
    period = 40000
    start_hi = min(int(x['submit_us'])-period*i for i,x in enumerate(left))
    start_lo = max(int(right[-1][k]) for k in ('idle_us','complete_us'))-t['wall_us']
    assert start_hi-start_lo==t['start_uncertainty_us']==61
    certain = []
    for i,x in enumerate(right[:-1],1):
        finish = int(x['complete_us'])
        if finish >= start_hi+period*i:
            certain.append(dict(serial=i,min_us=finish-(start_hi+period*i),
                                max_us=finish-(start_lo+period*i)))
        else:
            assert finish<start_lo+period*i
    assert certain == t['complete_at_or_after_next_goal']['certain']
    assert [v['serial'] for v in certain] == ([20,50] if number==7 else [5,15,45,80,115,130])
    key = (path.stat().st_size, run, ident, result['sha256'], result['trigger'])
    r['metadata'](meta,*key)
    for field in ('id','size_in_bytes','name','digest','expired','workflow_run.id',
                  'workflow_run.repository_id','workflow_run.head_repository_id',
                  'workflow_run.head_branch','workflow_run.head_sha'):
        mutated = deepcopy(meta)
        value = mutated['artifacts'][0]
        if field.startswith('workflow_run.'):
            value = value['workflow_run']
        value[field.split('.')[-1]]=None
        refused(r['metadata'],mutated,*key)
    print(f'Present #{number} PASS: 300 pairs, 299 UST gaps, {len(certain)} next deadlines, '
          '10 metadata mismatches refused.')
    return result


script = (HERE.parents[1]/'tl11/marco/check.sh').read_bytes()
r['protocol'](script[:1929],False)
refused(r['protocol'],script[:1929],True)
refused(r['protocol'],script+b'\n',False)
refused(r['protocol'],script+b'\n',True)
a = test(52340558274,7,18067814760)
b = test(52557348360,8,18160406142)
assert a['separate_audio']==b['separate_audio']
print('Two-output window: 12 Copy, 12 early Idle, 12 ignored Idle, 7 inconsistent reports refused.')
