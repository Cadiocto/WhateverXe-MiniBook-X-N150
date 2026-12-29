#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Recover bounds on the monotonic movie() schedule of Xvfb runs 7 and 8."""
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import sys
import zipfile

HERE = Path(__file__).resolve().parent
R = HERE.parents[1]
G = HERE.parent/'graphics'
review7 = runpy.run_path(str(G/'review7.py'))
join = runpy.run_path(str(G/'join.py'))
percentiles = join['metrics']['percentiles']
require = join['metrics']['require']
STEP = 40000
COUNT = 300
PINS = {
    'tl11/marco/present.c':'8453a382cf36dabbd2ef451e68c338324f3487886af3c30d9deb47a970b5f833',
    'tl11/media/avsync.c':'94f506629bd9dcfa59fbde08e5c22cbed83d3781968c36d6a7f492d0f39d8f38',
}


CHECK7 = '45fd86620e192dbd6c0d7873c55478906b4c1e6ac52fe64de157991546452a7e'
CHECK8 = 'a0dc9b3d25bafd2a5ec19dea4b53c06a3210d8341789f44422535e39f4aaefd1'
ARCHIVE8 = '0877bbb7eea30df770445c439f1daf888ca867d4da533327d95d8eafacc2e52b'
HEAD8 = '6918800a615ce6f41cfbf88d61820b6184e1865a'
PARENT8 = '9551cc3402492ddb7704da7d2c1ec449cb8417b3'
RUN8, ID8 = 52557348360, 18160406142
WINDOW_PINS = {
    'ci.sh':'12301300ba26f87febf053a83146532c94745e36e3d850f015cd4beab6187448',
    'window.h':'9f3b1913939f296691663a5c32c02cf1baed38133d764ca7265d0771831a63a8',
    'window.c':'57a808cc9d24881f11b4b1114881a5bd2c98e1786869fb1aa886165deb834ebe',
    'xvfb.c':'3323bd1973ebf7b6c937d0d2c268013f8e4f0e4da6a569ba14e8b1cee4ae86f2',
    'xvfb.sh':'d089c4a9640cfe64cfa2201b6f311b43655938187e612516ee7bb41b8460f6f1',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def protocol(script, new):
    # #8 appended an independent isolated Xvfb invocation. Check both the
    # complete file and the exact older prefix, never accept an arbitrary tail.
    if not new and sha(script)==CHECK7:
        return
    require(sha(script)==CHECK8 and sha(script[:1929])==CHECK7,'different movie protocol')


def metadata(obj, size, run, artifact, digest, head):
    require(obj['total_count']==len(obj['artifacts'])==1,'artifact count')
    m, = obj['artifacts']
    wf = m['workflow_run']
    require(m['id']==artifact and m['name']==f'TL11-present-{run}-1' and
            m['expired'] is False and m['size_in_bytes']==size and m['digest']=='sha256:'+digest
            and wf['id']==run and wf['repository_id']==wf['head_repository_id']==1455406919
            and wf['head_branch']=='agent/oi-intel-n150-gpu' and wf['head_sha']==head,
            'artifact metadata')


def window8(log, window, packages):
    # CI tees the second server's output both to window.log and to the
    # end of present.log, after the JSON report and apt download messages.
    _, body = log.split('END composite.csv\n')
    summary,end = json.JSONDecoder().raw_decode(body)
    require(body[end:].startswith('\nGet:1 ') and body[end:].endswith(window)
            and body.count(window)==1,'separate window transcript')
    lines = window.splitlines()
    require(len(lines)==8 and lines[0]==lines[3] and 'llvmpipe' in lines[0]
            and lines[1]=='CPU only, before Xvfb: 12 rotated frames, 27648000 RGB checks. No X events.'
            and lines[4]=='Xvfb Present 1.0, 1200x1920x24'
            and lines[5]=='Xvfb PASS 1..12, 12 Complete Copy, 12 owner Idle (12 early), 12 unrelated Idle ignored.'
            and lines[6]=='27648000 window pixels checked after Present. CPU upload, no PRIME, Marco or hardware.'
            and lines[2]==lines[7] and 'No physical display or GPU.' in lines[7], 'window evidence')
    require(sha(packages)=='393e729e8f2ffdca570d7410db0d81feada9fb6174a0348828e567ba35713241'
            and len(packages.splitlines())==14,'header package manifest')
    return summary, dict(complete_copy=12,owner_idle=12,early_idle=12,
        unrelated_idle_ignored=12,pixels_after_present=27648000,offline_rgb_checks=27648000,
        protocol='Present 1.0', renderer=lines[0], window_log_sha256=sha(window.encode('ascii')),
        package_manifest_sha256=sha(packages), ust_gap_us=None,
        scope='Separate Xvfb, 1200x1920x24, CPU upload. No timestamps, PRIME or Marco session.')


def stage(log, name):
    _, rest = log.split('BEGIN '+name+'.csv\n')
    body, _ = rest.split('END '+name+'.csv\n')
    return body


def rows(body):
    return [{key:int(x[key]) for key in ('serial','submit_us','complete_us','idle_us',
                                          'msc','ust_us')}
            for x in csv.DictReader(io.StringIO(body),strict=True)]


def bounds(samples, first, last):
    return dict(lower_us=percentiles([v-last for v in samples]),
                upper_us=percentiles([v-first for v in samples]))


def overrun(low, high):
    # The next nominal submission starts at PTS_i+40000. The last row
    # has no following frame in this particular movie.
    certain, possible = [], []
    longest = current = 0
    for i, (a,b) in enumerate(zip(low[:-1], high[:-1], strict=True),1):
        require(a <= b, 'inverted bounds')
        current = current+1 if a >= STEP else 0
        longest = max(longest,current)
        if a >= STEP:
            certain.append(dict(serial=i, min_us=a-STEP, max_us=b-STEP))
        elif b >= STEP:
            possible.append(i)
    return dict(certain=certain, uncertain=possible, longest_certain_run=longest,
                tested_following_goals=len(low)-1)


def cadence(trace):
    delta = [b['ust_us']-a['ust_us'] for a,b in zip(trace,trace[1:])]
    msc = [b['msc']-a['msc'] for a,b in zip(trace,trace[1:])]
    require(sum(delta)>0 and sum(msc)>0, 'clock unavailable')
    total, slots = sum(delta),sum(msc)
    histogram = {str(n): k for n,k in sorted(Counter(msc).items())}
    return dict(server_millihz=round(10**9*slots/total),
                event_millihz=round(10**9*len(delta)/total), msc_steps=histogram,
                ust_gap_us=percentiles(delta), abs_gap_minus_40000_us=percentiles(
                    [abs(t-STEP) for t in delta]), repeated_ust=delta.count(0),
                repeated_msc=msc.count(0))


def timing(client, composite, wall, cpu):
    joined = join['join'](client, composite)
    a, b = rows(client), rows(composite)
    require(len(a)==len(b)==COUNT and 0<cpu<=wall, 'movie size or CPU')
    left_done = [max(x['complete_us'],x['idle_us']) for x in a]
    right_done = [max(x['complete_us'],x['idle_us']) for x in b]
    wait = [done-x['submit_us'] for x,done in zip(a,left_done)]
    hop = [x['submit_us']-done for x,done in zip(b,left_done)]
    present = [x['complete_us']-x['submit_us'] for x in b]
    total = [sum(t) for t in zip(wait,hop,present,strict=True)]
    require(percentiles(total)==joined['input_submit_to_output_complete_us'], 'missing stage')
    # movie() takes its final wall timestamp *after* the last event pair.
    # Every client submit follows clock_nanosleep with an absolute deadline.
    # Only use monotonic process-side stamps for these two inequalities.
    first = max(0, right_done[-1]-wall)
    last = min(x['submit_us']-i*STEP for i,x in enumerate(a))
    require(first<=last, 'infeasible movie start')
    done = [x['complete_us']-i*STEP for i,x in enumerate(b)]
    slot_delays = [y['msc']-x['msc'] for x,y in zip(a,b)]
    return dict(frames=COUNT, period_us=STEP, start_uncertainty_us=last-first,
        client_cpu_us=cpu, wall_us=wall, client_cpu_one_core_ppm=round(1000000*cpu/wall),
        client_release_pair_us=percentiles(wait), release_to_output_submit_us=percentiles(hop),
        output_submit_to_complete_us=percentiles(present),
        client_submit_to_output_complete_us=percentiles(total),
        goal_to_output_complete=bounds(done,first,last),
        complete_at_or_after_next_goal=overrun([t-last for t in done],[t-first for t in done]),
        input_to_output_msc=percentiles(slot_delays),
        input_to_output_ust_us=percentiles([y['ust_us']-x['ust_us'] for x,y in zip(a,b)]),
        input=cadence(a),output=cadence(b),skip_events=sum(
            joined[stage]['modes']['Skip'] for stage in ('client','composite')),
        scope='300 predecoded H.264 frames on Xvfb. Client CPU excludes decoder and server. '
              'No readback, audio, physical display or MATE session in this timed loop.')


def audio_checks(text, local):
    tests = text.splitlines()
    require(len(tests)==8 and all(local.splitlines().count(x)==1 for x in tests),
            'different simulated audio runs')
    observed = []
    for line in tests[2:]:
        found = re.fullmatch(r'H.264 CPU with audio, simulated VA, cut=(\d+) sync_error=(\d+) '
                             r'syncs=(\d+) preroll=(\d+) dropped=(\d+) dispatched=(\d+)',line)
        require(found is not None, 'audio scenario')
        cut,error,sync,pre,drop,output = map(int,found.groups())
        require(pre+drop+output+error==sync,'unaccounted sample')
        observed.append((cut,error,sync,pre,drop,output))
    require(observed==[(0,0,36,0,3,33),(36000760001,0,24,8,0,16),
                       (36000040001,0,36,2,0,34),(36001400000,0,12,11,0,1),
                       (36001400001,0,12,12,0,0),(36000040001,1,1,0,0,0)],'unexpected cut')
    return dict(agreeing_cases=len(observed), total_syncs=sum(v[2] for v in observed),
                preroll=sum(v[3] for v in observed), dropped=sum(v[4] for v in observed),
                dispatched=sum(v[5] for v in observed), failed_syncs=sum(v[1] for v in observed),
                scope='Separate CPU tests with simulated VA. No clock correspondence to timed Xvfb.')


def analyze(path):
    data = path.read_bytes()
    digest = sha(data)
    require(digest in (review7['ARCHIVE'],ARCHIVE8),'different archive')
    new = digest==ARCHIVE8
    for name,pin in PINS.items():
        require(sha((R/name).read_bytes())==pin,'different movie protocol')
    protocol((R/'tl11/marco/check.sh').read_bytes(),new)
    run,artifact,head = ((RUN8,ID8,HEAD8) if new else
        (52340558274,18067814760,review7['INPUT'].splitlines()[0].decode('ascii')))
    meta = path.with_name('artifacts.json')
    # #7 also supports its original standalone ZIP invocation.
    if new or meta.exists():
        metadata(json.loads(meta.read_bytes()),len(data),run,artifact,digest,head)
    extra = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        log = archive.read('present.log').decode('ascii')
        media = archive.read('avsync.log').decode('ascii')
        if new:
            for name,pin in WINDOW_PINS.items():
                require(sha((G/'window'/name).read_bytes())==pin,'different window protocol')
            require(sorted(archive.namelist())==['avsync.log','compile.log','input','present.log',
                'window-packages.txt','window.log'] and archive.testzip() is None,'ZIP members')
            require(archive.read('input')==(head+'\n'+PARENT8+'\n').encode('ascii'),'input commits')
            original, window = window8(log,archive.read('window.log').decode('ascii'),
                                       archive.read('window-packages.txt'))
            require(join['join'](stage(log,'client'),stage(log,'composite'))==original,'CI summary')
            extra = dict(parent=PARENT8, separate_window=window,
                         trace_sha256={k:original[k]['trace_sha256'] for k in ('client','composite')})
        else:
            original = review7['review'](path)
    header, = re.findall(r'^Xvfb timed H.264 RGB upload and moving XRender viewport, 300 frames, '
                         r'client_cpu_us=(\d+) wall_us=(\d+) '
                         r'\(no readback, decode and X server CPU excluded\)$',log,re.M)
    cpu, wall = map(int,header)
    movie = timing(stage(log,'client'),stage(log,'composite'),wall,cpu)
    require(movie['output']['ust_gap_us']==original['composite']['non_skip_interval_ust_us'],
            'different time series')
    return dict(run=run, artifact=artifact, sha256=digest, trigger=head, timing=movie, **extra,
        separate_audio=audio_checks(media,(HERE.parent/'media/results.txt').read_text('utf8')),
        gpu='UNVERIFIED', scanout='UNVERIFIED', audio_to_display_us=None)


if __name__ == '__main__':
    print(json.dumps(analyze(Path(sys.argv[1])),indent=2,sort_keys=True))
