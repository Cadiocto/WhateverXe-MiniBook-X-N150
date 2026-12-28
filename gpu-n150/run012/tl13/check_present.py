"""Cross-check a single serial Present trace using TL12. Never qualifies hardware."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import runpy

SHA = '146d3ca5168bb484b1e05ceebce38d1a02da2691242acad414dad64660a3ccf5'
FIELDS = 'window selector pixmap serial mode submit_us complete_us idle_us ust_us msc target_msc video_pts_us audio_pts_us'.replace(' ', ',')


def summarize(metrics, data):
    m = metrics(io.StringIO(data))
    previous = None
    n = repeated_msc = repeated_ust = skip = longest_skip = 0
    for row in csv.DictReader(io.StringIO(data), strict=True):
        if row['mode'] == 'Skip':
            skip += 1
            longest_skip = max(longest_skip, skip)
            continue
        skip = 0
        n += 1
        pair = int(row['msc']), int(row['ust_us'])
        if previous is not None:
            repeated_msc += int(pair[0] == previous[0])
            repeated_ust += int(pair[1] == previous[1])
        previous = pair
    if n != m['completed_non_skip'] or m['submitted'] != n + m['modes']['Skip']:
        raise ValueError('inconsistent frame counts')
    m.update(longest_skip_sequence=longest_skip,
             repeats_msc_non_skip=repeated_msc, repeats_ust_non_skip=repeated_ust,
             interval_count=max(0, n-1), hardware='UNVERIFIED', scanout='UNVERIFIED')
    return m


def samples(count, skips=(), repeat=False, pause=False):
    # Synthetic 50 Hz inputs. The actual panel clock is unknown.
    rows = [FIELDS]
    for i in range(count):
        mode = 'Skip' if i in skips else 'Copy'
        t = i * 20000 + (80000 if pause and i >= 150 else 0)
        ust, msc = (20000, 1) if repeat and i == 1 else (t + 20000, t // 20000 + 1)
        rows.append(f'31,5,50,{i+1},{mode},{t},{t+800},{t+900},{ust},{msc},0,,')
    return '\n'.join(rows) + '\n'


def selftest(metrics):
    def check(ok):
        if not ok:
            raise ValueError('timing self-test failed')
    a = summarize(metrics, samples(300, pause=True))
    b = summarize(metrics, samples(5, skips=(1, 2, 4)))
    c = summarize(metrics, samples(4, skips=range(4)))
    d = summarize(metrics, samples(3, repeat=True))
    g = a['non_skip_interval_ust_us']
    check((a['interval_count'], g['p99'], g['maximum']) == (299, 20000, 100000))
    check((b['interval_count'], b['longest_skip_sequence']) == (1, 2))
    check(c['non_skip_interval_ust_us'] is None and c['interval_count'] == 0)
    check((d['repeats_msc_non_skip'], d['repeats_ust_non_skip']) == (1, 1))
    print('4 synthetic cases passed. Rare stall p99 20000 us, maximum 100000 us. Hardware UNVERIFIED.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('repository', type=Path)
    cli.add_argument('trace', nargs='?', type=Path)
    args = cli.parse_args()
    tool = args.repository / 'gpu-n150/run012/tl12/desktop/frames.py'
    if hashlib.sha256(tool.read_bytes()).hexdigest() != SHA:
        raise SystemExit('Unexpected TL12 frames.py. Recheck the version before comparing traces.')
    metrics = runpy.run_path(str(tool))['metrics']
    if args.trace:
        print(json.dumps(summarize(metrics, args.trace.read_text(encoding='ascii')), indent=2))
    else:
        selftest(metrics)
