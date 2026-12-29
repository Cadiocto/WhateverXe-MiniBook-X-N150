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
    wall_us=250000, cpu_us=123, max_late_us=2000, max_drop_late_us=120000)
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
bad += [emit([dict(r,max_drop_late_us=str(n)) for r in records])
        for n in (0, 36000081401, 36000242001, 1 << 63)]
# The final pre-VPP drop precedes row 3, not later ready drops on row 5.
# Audio after row 3 cannot increase any earlier pre-VPP lateness.
peak_bound = emit([dict(r,max_drop_late_us='36000081400') for r in records])
assert account(events, peak_bound)['account']['max_drop_late_us'] == 36000081400
bad.append(emit([dict(r,dropped='0',total_dropped='0') for r in records]))
legacy = ''.join(row.rsplit(',',1)[0]+'\n' for row in counts.splitlines())
assert account(events, legacy)['account']['max_drop_late_us'] is None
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
none = emit([dict(r,dropped='0',dropped_ready='0',total_dropped='0',total_ready='0',max_drop_late_us='0') for r in records])
zero = account(silent, none)['account']
assert zero['eligible'] == 6 and zero['total_lost'] == 2 and zero['longest_loss'] == 1
# A perfect sequence of X Copy events can still hide seven local drops.
copy_only = emit([dict(r,skip='0',total_skip='0') for r in records])
clean_x = account(events.replace(',Skip,', ',Copy,'), copy_only)['account']
assert clean_x['server_skip'] == 0 and clean_x['total_lost'] == 7
assert clean_x['longest_loss'] == 3 and clean_x['loss_runs'] == 4
print('Frame accounting: 3 pre-VPP, 4 ready, 2 Skip, longest combined run 4. '
      '%d altered traces refused.' % (len(bad)+2))

# Gaps between non-Skip UST and corresponding PTS must keep VFR steps.
stats = report['cadence']
assert stats['absolute_ust_step_minus_video_step_us'] == dict(
    p50=0, p95=40000, p99=40000, minimum=0, maximum=40000, samples=3)
assert stats['longest_ust_msc_repeat'] == stats['repeated_ust_msc'] == 0
raw = list(csv.DictReader(io.StringIO(events)))
def series(rows):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()
# The first three non-Skip frames have equal stamps, with one Skip
# between the first and second. Count repeated transitions, not pixels.
same = [dict(r, ust_us=raw[0]['ust_us'], msc=raw[0]['msc']) if i<=3 else r
        for i,r in enumerate(raw)]
bursts = account(series(same), counts)['cadence']
assert bursts['repeated_ust_msc'] == bursts['longest_ust_msc_repeat'] == 2
assert bursts['absolute_ust_step_minus_video_step_us']['maximum'] == 120000
one = [dict(r, ust_us=same[i]['ust_us']) for i,r in enumerate(raw)]
assert account(series(one), counts)['cadence']['repeated_ust_msc'] == 0
offset = [dict(r,ust_us=str(int(r['ust_us'])+10**10)) for r in raw]
assert account(series(offset), counts)['cadence'] == stats
skipped = [dict(r,mode='Skip') for r in raw]
skip_counts = emit([dict(r,skip='1',total_skip='6') for r in records])
assert account(series(skipped), skip_counts)['cadence']['absolute_ust_step_minus_video_step_us'] is None
print('Pre-VPP peak isolated. Legacy peak unknown. VFR, Skip, repeated UST/MSC and epoch shift passed.')

# Distinguish the longest interval from actual positive PTS-relative delay.
# Include drops after the opening Copy through the closing Copy, ignoring
# any preceding local drops and any trailing Skip that has no endpoint.
assert stats['longest_non_skip_interval'] == dict(
    first_serial=1, last_serial=3, ust_gap_us=80000, pts_gap_us=80000,
    excess_us=0, submit_gap_us=80000, before_vpp=2, ready_before_x=1, server_skip=1)
assert stats['largest_positive_excess'] is None
slow = [dict(r, ust_us=str(int(r['ust_us']) + 25000*(i>=4))) for i,r in enumerate(raw)]
lag = account(series(slow), counts)['cadence']
assert lag['longest_non_skip_interval'] == stats['longest_non_skip_interval']
assert lag['largest_positive_excess'] == dict(
    first_serial=4, last_serial=5, ust_gap_us=65000, pts_gap_us=40000,
    excess_us=25000, submit_gap_us=40000, before_vpp=0, ready_before_x=3, server_skip=0)
for mask in range(64):
    copies = [i for i in range(6) if not mask & (1 << i)]
    side = [dict(r,skip=str(int(i not in copies)),total_skip=str(6-len(copies)))
            for i,r in enumerate(records)]
    frames = [dict(r,mode='Copy' if i in copies else 'Skip') for i,r in enumerate(raw)]
    info = account(series(frames),emit(side))
    row = info['cadence']['longest_non_skip_interval']
    assert info['cadence']['largest_positive_excess'] is None
    if len(copies)<2:
        assert row is None and info['non_skip_interval_ust_us'] is None
        continue
    # Uniform UST steps mean that the first widest index gap wins.
    i,j = max(zip(copies,copies[1:]),key=lambda pair: pair[1]-pair[0])
    assert (row['first_serial'], row['last_serial']) == (i+1, j+1)
    assert row['ust_gap_us'] == (j-i)*40000 == info['non_skip_interval_ust_us']['maximum']
    assert row['before_vpp'] == sum([1,0,2,0,0,0][i+1:j+1])
    assert row['ready_before_x'] == sum([0,1,0,0,3,0][i+1:j+1])
    assert row['server_skip'] == j-i-1
print('64 Skip masks: worst interval endpoints, local losses, VFR and distinct positive excess verified.')
