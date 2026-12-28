# SPDX-License-Identifier: MIT
"""Reproduce the measured split and distinguish it from the audio fixture."""
from pathlib import Path
import csv
import io
import json
import runpy
import sys
import zipfile

HERE = Path(__file__).resolve().parent
r = runpy.run_path(str(HERE/'review.py'))
path = Path(sys.argv[1])
result = r['analyze'](path)
assert result == json.loads((HERE/'timing7.json').read_text('ascii'))
with zipfile.ZipFile(path) as archive:
    text=archive.read('present.log').decode('ascii')
    audio=archive.read('avsync.log').decode('ascii')
local=(HERE.parent/'media/results.txt').read_text('utf-8')
left = r['stage'](text,'client')
right = r['stage'](text,'composite')
t = result['timing']
wall, cpu = t['wall_us'], t['client_cpu_us']
assert t['start_uncertainty_us']==61
assert t['complete_at_or_after_next_goal']['certain']==[
    {'serial':20,'min_us':359,'max_us':420},{'serial':50,'min_us':373,'max_us':434}]
assert t['input_to_output_msc']['minimum']==t['input_to_output_msc']['maximum']==1
assert result['audio_to_display_us'] is None
for offset in (0,10**9):
    def shift(body):
        raw = list(csv.reader(io.StringIO(body)))
        for row in raw[1:]:
            row[8] = str(int(row[8])+offset)
        return ''.join(','.join(row)+'\n' for row in raw)
    # Moving the UST origin cannot change any clock interval.
    assert r['timing'](shift(left),shift(right),wall,cpu)==t
for extra in (100,10000):
    item=r['timing'](left,right,wall+extra,cpu)
    assert item['start_uncertainty_us']==61+extra
    assert item['goal_to_output_complete']['lower_us']==t['goal_to_output_complete']['lower_us']
assert r['timing'](left,right,wall+10000,cpu)['complete_at_or_after_next_goal']['uncertain']
assert r['overrun']([40000,45000,39000,52000],[40001,48000,41000,53000])=={
    'certain':[{'serial':1,'min_us':0,'max_us':1},{'serial':2,'min_us':5000,'max_us':8000}],
    'uncertain':[3],'longest_certain_run':2,'tested_following_goals':3}
bad = [(r['timing'],args) for args in [
    (left,right,wall-62,cpu), (left,right,wall,0), (left,right,wall,wall+1),
    (left,left,wall,cpu), (right,left,wall,cpu), (left,right.replace(',Copy,',',Skip,',1),wall,cpu),
    (left,right.replace(',Copy,',',Flip,',1),wall,cpu),
    (left,right.replace(',0,,\n',',0,10,10\n',1),wall,cpu)]]
for label in ('syncs=36','dispatched=33','preroll=8','sync_error=1','cut=36000040001'):
    changed=audio.replace(label,label+'0',1)
    assert changed!=audio
    bad.append((r['audio_checks'],(changed,local)))
for fn,args in bad:
    try:
        fn(*args)
    except ValueError:
        pass
    else:
        raise AssertionError('expected rejection')
print('Present #7 matches. Independent UST origin, deadline bounds, ambiguous case, '
      '%d altered timings and A/V series refused.' % len(bad))
