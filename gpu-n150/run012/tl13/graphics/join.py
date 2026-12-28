# SPDX-License-Identifier: MIT
"""Two serialized sources from one invocation of the private Xvfb client."""
import csv
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parents[1]
tools = runpy.run_path(str(here / 'check_present.py'))
frames = here.parent / 'tl12/desktop/frames.py'
if hashlib.sha256(frames.read_bytes()).hexdigest() != tools['SHA']:
    raise RuntimeError('unrecognized metrics')
metrics = runpy.run_path(str(frames))


def join(client, composite):
    result = {}
    streams = []
    for name, data in [('client', client), ('composite', composite)]:
        summary = tools['summarize'](metrics['metrics'], data)
        if summary['modes']['Copy'] != 300 or summary['submitted'] != 300:
            raise ValueError('incomplete Copy series')
        rows = list(csv.DictReader(io.StringIO(data)))
        summary['early_idle'] = sum(int(r['idle_us']) < int(r['complete_us']) for r in rows)
        summary['trace_sha256'] = hashlib.sha256(data.encode('ascii')).hexdigest()
        result[name] = summary
        streams.append(rows)
    # In movie() both windows, both event selectors, one client pixmap
    # and two output pixmaps coexist on one connection. Their XIDs cannot
    # overlap. The general-purpose TL12 analyzer still handles other layouts.
    left, right = streams
    source = left[0]['pixmap']
    output = (right[0]['pixmap'], right[1]['pixmap'])
    if len({source, *output, left[0]['window'], left[0]['selector'],
            right[0]['window'], right[0]['selector']}) != 7:
        raise ValueError('resource alias in timed scene')
    delays = []
    previous_end = 0
    previous_ust = previous_msc = 0
    for i, (a, b) in enumerate(zip(*streams, strict=True), 1):
        if (a['pixmap'] != source or b['pixmap'] != output[(i-1) % 2] or
                int(a['serial']) != i or int(b['serial']) != i or
                any(t['target_msc'] != '0' or t['audio_pts_us'] or
                    t['video_pts_us'] for t in (a, b)) or
                previous_end > int(a['submit_us']) or
                max(int(a['complete_us']), int(a['idle_us'])) > int(b['submit_us']) or
                not previous_ust <= int(a['ust_us']) <= int(b['ust_us']) or
                not previous_msc <= int(a['msc']) <= int(b['msc'])):
            raise ValueError(f'wrong frame or stage at {i}')
        previous_ust, previous_msc = int(b['ust_us']), int(b['msc'])
        previous_end = max(int(b['complete_us']), int(b['idle_us']))
        delays.append(int(b['complete_us']) - int(a['submit_us']))
    result['input_submit_to_output_complete_us'] = metrics['percentiles'](delays)
    result['scope'] = 'one X connection, two windows, no physical scanout or audio'
    return result


if __name__ == '__main__':
    data = [Path(p).read_text(encoding='ascii') for p in sys.argv[1:]]
    print(json.dumps(join(*data), indent=2))
