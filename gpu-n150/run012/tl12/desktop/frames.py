# SPDX-License-Identifier: MIT
"""Offline metrics for one serialized Present stream, no GPU attribution."""
import csv
import json
from pathlib import Path
import re
import sys

FIELDS = 'window selector pixmap serial mode submit_us complete_us idle_us ust_us msc target_msc video_pts_us audio_pts_us'.split()
MODES = ('Copy', 'Flip', 'SuboptimalCopy', 'Skip')


def require(ok, what):
    if not ok:
        raise ValueError(what)


def number(s, bits=64):
    require(isinstance(s, str) and re.fullmatch(r'0|[1-9][0-9]{0,19}', s)
            and int(s) < 1 << bits, 'unsigned integer')
    return int(s)


def percentiles(values):
    if not values:
        return None
    data = sorted(values)
    return dict({f'p{q}': data[(q * len(data) + 99) // 100 - 1] for q in (50, 95, 99)},
                minimum=data[0], maximum=data[-1], samples=len(data))


def metrics(file):
    rows = csv.DictReader(file, strict=True)
    require(rows.fieldnames == FIELDS, 'header')
    reusable = {}
    modes = dict.fromkeys(MODES, 0)
    latencies, holds, gaps, av, lateness = [], [], [], [], []
    identity = seq = timestamps = has_video = prev_seq_time = prev_ust = prev_pts = None
    for line in rows:
        require(None not in line and None not in line.values(), 'row width')
        route = tuple(number(line[k], 32) for k in ('window', 'selector'))
        pixmap = number(line['pixmap'], 32)
        serial = number(line['serial'], 32)
        require(all(route) and (identity is None or identity == route), 'route')
        require(serial and (seq is None or serial == seq + 1), 'serial discontinuity')
        identity, seq = route, serial
        mode = line['mode']
        require(mode in MODES, 'Complete mode')
        modes[mode] += 1
        submit, complete, idle, ust, msc, target = (
            number(line[k]) for k in ('submit_us', 'complete_us', 'idle_us',
                                      'ust_us', 'msc', 'target_msc'))
        require(submit <= min(complete, idle) and
                (prev_seq_time is None or prev_seq_time <= submit), 'local clock or overlap')
        require(pixmap and reusable.get(pixmap, 0) <= submit, 'pixmap still busy')
        reusable[pixmap] = idle
        require(ust and msc and (timestamps is None or
                (timestamps[0] <= ust and timestamps[1] <= msc)), 'UST/MSC reset')
        require(not target or mode == 'Skip' or target <= msc, 'before target MSC')
        timestamps, prev_seq_time = (ust, msc), complete
        latencies.append(complete - submit)
        holds.append(idle - submit)
        v, a = line['video_pts_us'], line['audio_pts_us']
        require(bool(v) == bool(a) and has_video in (None, bool(v)), 'missing A/V clock')
        has_video = bool(v)
        if has_video:
            pts, audio = number(v), number(a)
            require(prev_pts is None or (prev_pts[0] < pts and prev_pts[1] <= audio), 'A/V reset')
            prev_pts = pts, audio
        if mode == 'Skip':
            continue
        if target:
            lateness.append(msc - target)
        if prev_ust is not None:
            gaps.append(ust - prev_ust)
        prev_ust = ust
        if has_video:
            av.append(audio - pts)
    require(seq is not None, 'empty stream')
    return dict(submitted=len(latencies), modes=modes, completed_non_skip=len(latencies)-modes['Skip'],
                submit_to_complete_us=percentiles(latencies), submit_to_idle_us=percentiles(holds),
                non_skip_interval_ust_us=percentiles(gaps), lateness_msc=percentiles(lateness),
                audio_minus_video_us=percentiles(av), absolute_av_us=percentiles(list(map(abs, av))),
                hardware='UNVERIFIED', scanout='UNVERIFIED')


if __name__ == '__main__':
    with Path(sys.argv[1]).open('r', encoding='ascii', newline='') as source:
        print(json.dumps(metrics(source), indent=2, sort_keys=True))
