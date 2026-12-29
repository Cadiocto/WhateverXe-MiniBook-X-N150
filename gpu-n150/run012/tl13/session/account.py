# SPDX-License-Identifier: MIT
"""Join the paired CSVs after a successful playback and n150_video_finish.

Use n150_video_trace(events, screen) and n150_video_account(counts, screen)
from the same process before another n150_video_begin. Both must succeed.
Compile all screen users with N150_VIDEO_TRACE, including after ABI changes.
Run from the staged tree made by tl13/session/panel.sh or trace.sh with
    python3 -IB tl13/media/account.py virtual.csv counts.csv
The original Present log alone cannot prove how many frames reached VPP.
"""
import csv
import io
import json
from pathlib import Path
import runpy
import sys

metrics = runpy.run_path(str(Path(__file__).with_name('metrics.py')))
number, require = metrics['base']['number'], metrics['base']['require']
KEY = 'window selector pixmap serial submit_us video_pts_us'.split()
TOTAL = 'wall_us cpu_us max_late_us'.split()
COUNTS = 'submitted total_dropped total_ready total_skip'.split()
LEGACY = KEY + ['dropped', 'dropped_ready', 'skip'] + COUNTS + TOTAL
FIELDS = LEGACY + ['max_drop_late_us']


def cadence(rows):
    # Compare differences only. UST and video PTS need no common epoch.
    # A Skip gives no displayed timestamp. Retain the PTS gap across it.
    kept = [row for row in rows if row['mode'] != 'Skip']
    errors = []
    repeats = longest = run = 0
    for a, b in zip(kept, kept[1:]):
        delta = int(b['ust_us']) - int(a['ust_us'])
        step = int(b['video_pts_us']) - int(a['video_pts_us'])
        errors.append(abs(delta - step))
        repeated = not delta and a['msc'] == b['msc']
        repeats += repeated
        run = run + 1 if repeated else 0
        longest = max(longest, run)
    return dict(absolute_ust_step_minus_video_step_us=metrics['percentiles'](errors),
                repeated_ust_msc=repeats, longest_ust_msc_repeat=longest)


def account(events, counters):
    summary = metrics['analyze'](events)
    rows = list(csv.DictReader(io.StringIO(events), strict=True))
    reader = csv.DictReader(io.StringIO(counters), strict=True)
    require(reader.fieldnames in (FIELDS, LEGACY), 'counter fields')
    has_peak = reader.fieldnames == FIELDS
    timing_fields = TOTAL + (['max_drop_late_us'] if has_peak else [])
    before = ready = run = runs = longest = 0
    last_drop_audio = 0
    elapsed = totals = None
    for frame, snapshot in zip(rows, reader, strict=True):
        require(None not in snapshot and None not in snapshot.values() and
                all(frame[k] == snapshot[k] for k in KEY), 'counter identity')
        skip = frame['mode'] == 'Skip'
        require(snapshot['skip'] == str(int(skip)), 'skip mismatch')
        counts = tuple(number(snapshot[key]) for key in COUNTS)
        require(totals is None or totals == counts, 'different frame totals')
        totals = counts
        times = {key: number(snapshot[key], 63) for key in timing_fields}
        require(elapsed is None or elapsed == times, 'different session totals')
        elapsed = times
        # Audio sampling in present_copy precedes both Copy and Skip.
        # Local drops can raise the maximum beyond the submitted frames.
        if summary['audio_sampled']:
            late = int(frame['audio_pts_us']) - int(frame['video_pts_us'])
            require(late <= times['max_late_us'], 'maximum lateness below audio sample')
        a, b = number(snapshot['dropped']), number(snapshot['dropped_ready'])
        require(a >= before and b >= ready and a + b + len(rows) < 1 << 64,
                'local drop count decreased or overflowed')
        require(summary['audio_sampled'] or not (a or b), 'unclocked drop')
        # All drops counted here occurred by this audio sample, not the
        # later sample on the final submitted frame. PTS are nonnegative.
        if a > before:
            last_drop_audio = int(frame['audio_pts_us'])
        # All new local drops precede this Present. An X Skip can join
        # several local runs. Do not infer dropped frames from VFR PTS.
        lost = (a - before) + (b - ready) + int(skip)
        if lost and not run:
            runs += 1
        run += lost
        longest = max(longest, run)
        if not skip:
            run = 0
        before, ready = a, b
    require(totals == (len(rows), before, ready, summary['modes']['Skip']), 'incomplete session')
    span = max(int(rows[-1][k]) for k in ('idle_us', 'complete_us')) - int(rows[0]['submit_us'])
    require(elapsed['wall_us'] >= span, 'wall time shorter than event span')
    # Legacy exports cannot establish the peak. Never manufacture a zero.
    peak = elapsed.setdefault('max_drop_late_us', None)
    if has_peak:
        require(bool(peak) == bool(before), 'pre-VPP peak inconsistent with drop count')
        if before:
            require(peak <= last_drop_audio, 'pre-VPP peak beyond last drop audio sample')
    summary['cadence'] = cadence(rows)
    summary['account'] = dict(**elapsed, before_vpp=before, ready_before_x=ready,
        server_skip=summary['modes']['Skip'], eligible=len(rows)+before+ready,
        completed_non_skip=summary['completed_non_skip'], loss_runs=runs, longest_loss=longest,
        total_lost=before+ready+summary['modes']['Skip'])
    summary['scope'] = ('Local frame drops and Present events. Excludes seek preroll. '
                        'Audio sampled before submit. Equal UST/MSC do not prove equal pixels. '
                        'No physical display timing.')
    return summary


if __name__ == '__main__':
    data, counts = (Path(arg).read_text('ascii') for arg in sys.argv[1:])
    print(json.dumps(account(data, counts), indent=2, sort_keys=True))
