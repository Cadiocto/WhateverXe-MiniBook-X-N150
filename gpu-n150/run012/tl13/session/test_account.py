# SPDX-License-Identifier: MIT
"""Companion to trace.sh, which runs the C collector on virtual event clocks."""
import csv
import io
from pathlib import Path
import runpy

account = runpy.run_path('account.py')['account']
events, counts = (Path(f).read_text('ascii') for f in ('account.csv', 'events.csv'))
report = account(events, counts)
assert report['video_pts_step_us']['maximum'] == 80000
assert report['account'] == dict(before_vpp=3, ready_before_x=4, server_skip=2, eligible=13,
    completed_non_skip=4, loss_runs=4, longest_loss=4, total_lost=9,
    wall_us=250000, cpu_us=123, max_late_us=2000)
assert report['hardware'] == report['scanout'] == 'UNVERIFIED'
records = list(csv.DictReader(io.StringIO(counts)))


def emit(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=records[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


bad = [counts.rstrip().rsplit('\n',1)[0], emit(records + records[-1:]),
       emit(records[::-1]), counts.replace('serial','frame',1),
       counts.replace('8,9,10,','8,9,10,,',1)]
for key in records[0]:
    rows = [r.copy() for r in records]
    # The second row has no new pre-VPP drop. Change the third row's
    # ready counter instead to test strict nondecrease of both counters.
    i = 2 if key == 'dropped_ready' else 1
    rows[i][key] = '0' if key in ('dropped','dropped_ready','skip') else str(int(rows[i][key])+1)
    bad.append(emit(rows))
bad += [emit([dict(r,wall_us=str(n)) for r in records]) for n in (201999, 1 << 63)]
# The largest Copy sample is 1800 us. The last Skip was 2000 us late.
assert report['absolute_av_us']['maximum'] == 1800
bad += [emit([dict(r,max_late_us=str(n)) for r in records]) for n in (0, 251, 1800, 1999)]
for peak in ('2000', '2001'):
    valid = emit([dict(r,wall_us='202000',max_late_us=peak) for r in records])
    assert account(events, valid)['account']['max_late_us'] == int(peak)
bad += [emit([dict(r,dropped=str(n)) for r in records]) for n in ((1 << 64)-10, 1 << 64)]
assert len(set(bad)) == len(bad)
for record in bad:
    try:
        account(events, record)
    except ValueError:
        pass
    else:
        raise AssertionError('malformed counter file accepted')
# Both files end on a valid row, yet both are missing the same final frame.
try:
    account(events.rstrip().rsplit('\n', 1)[0], bad[0])
except ValueError:
    pass
else:
    raise AssertionError('paired truncation accepted')
silent = '\n'.join(x.rsplit(',',1)[0]+',' if i else x
                   for i,x in enumerate(events.splitlines()))
try:
    account(silent, counts)
except ValueError:
    pass
else:
    raise AssertionError('audio-driven drop without an audio clock')
# Same event timings, no local drops. An 80 ms VFR step is not a lost frame.
none = emit([dict(r,dropped='0',dropped_ready='0',total_dropped='0',total_ready='0') for r in records])
zero = account(silent, none)['account']
assert zero['eligible'] == 6 and zero['total_lost'] == 2 and zero['longest_loss'] == 1
# A perfect sequence of X Copy events can still hide seven local drops.
copy_only = emit([dict(r,skip='0',total_skip='0') for r in records])
clean_x = account(events.replace(',Skip,', ',Copy,'), copy_only)['account']
assert clean_x['server_skip'] == 0 and clean_x['total_lost'] == 7
assert clean_x['longest_loss'] == 3 and clean_x['loss_runs'] == 4
print('Frame accounting: 3 pre-VPP, 4 ready, 2 Skip, longest combined run 4. '
      '%d altered traces refused.' % (len(bad)+2))
