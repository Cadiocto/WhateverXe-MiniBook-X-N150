# SPDX-License-Identifier: MIT
"""Use only synthetic traces emitted by trace.sh."""
import csv
import io
from pathlib import Path
import runpy

analyze = runpy.run_path('metrics.py')['analyze']
before,silent,av = (Path(f+'.csv').read_text('ascii') for f in ('before','silent','av'))
records = list(csv.DictReader(io.StringIO(silent)))
prior = list(csv.DictReader(io.StringIO(before)))
assert len(records)==len(prior)==300
for i,(old,new) in enumerate(zip(prior,records)):
    assert old['video_pts_us']==old['audio_pts_us']==new['audio_pts_us']==''
    assert new['video_pts_us']==str(36000000000+i*40000)
    assert old == dict(new,video_pts_us='')
a,b = analyze(av),analyze(silent)
assert a['audio_sampled'] is True and b['audio_sampled'] is False
assert a['absolute_av_us']['maximum']==2400 and b['absolute_av_us'] is None
assert b['audio_minus_video_us'] is None
for key in ('submitted','completed_non_skip','modes','submit_to_complete_us','same_non_skip_ust',
            'video_pts_step_us','ust_step_minus_video_step_us','early_idle','longest_skip'):
    assert a[key] == b[key]
assert b['video_pts_step_us']['minimum']==b['video_pts_step_us']['maximum']==40000
assert b['ust_step_minus_video_step_us']['minimum']==-40000
assert b['ust_step_minus_video_step_us']['maximum']==40000
assert b['ust_step_minus_video_step_us']['samples']==296
bad = [before] + [silent.replace(',36000040000,',','+str(x)+',',1)
                  for x in ('',-1,2**63,36000000000,36000080000,'036000040000')]
bad.extend([silent.replace(',36000040000,\n',',36000040000,36000040000\n',1),
            silent.replace('8,9,10,','8,9,9,'), silent.replace('8,9,10,','9,9,10,'),
            av.replace(',36000001000\n',',35999999999\n',1),
            av.replace(',36000001000\n',',\n',1), silent.replace('Copy,','Flip,',1),
            silent.replace('Copy,','unknown,',1), silent.replace('8,9,10,','8,9,10,,',1),
            silent.replace('window,','missing,',1), silent+silent.splitlines(True)[1]])
# A physical playback trace cannot represent local times beyond INT64_MAX.
# UST and MSC remain uint64_t even for a server with a different epoch.
single=records[-1].copy()
def emit(row):
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=row.keys())
    writer.writeheader()
    writer.writerow(row)
    return out.getvalue()
single.update(ust_us=str(2**64-1),msc=str(2**64-1),
              complete_us=str(2**63-1),idle_us=str(2**63-1))
assert analyze(emit(single))['submitted']==1
for key in ('complete_us','idle_us'):
    bad.append(emit(dict(single,**{key:str(2**63)})))
bad.append(emit(dict(single,submit_us=str(2**63),complete_us=str(2**63),
                     idle_us=str(2**63))))
assert len(set(bad))==len(bad)
for text in bad:
    try:
        analyze(text)
    except ValueError:
        pass
    else:
        raise AssertionError('unsafe trace accepted')
print('Silent PTS restored 300/300. A/V output unchanged. %d altered or incomplete traces refused.'%len(bad))
