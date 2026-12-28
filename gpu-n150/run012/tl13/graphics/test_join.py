# SPDX-License-Identifier: MIT
import runpy
import sys
from pathlib import Path

join = runpy.run_path(str(Path(__file__).with_name('join.py') if not sys.argv[1:] else Path(sys.argv[1])))
fields = join['tools']['FIELDS']


def series(k, audio=False):
    rows = [fields]
    for i in range(300):
        start = 100000 + i*40000 + k*1000
        pix = 30 + k + (i % 2 if k else 0)
        av = f'{start},{start}' if audio else ','
        rows.append(f'{10+k},{20+k},{pix},{i+1},Copy,{start},{start+750},'
                    f'{start+500},{start+200},{2*i+k+1},0,{av}')
    return '\n'.join(rows)+'\n'


a, b = series(0), series(1)
result = join['join'](a, b)
assert result['input_submit_to_output_complete_us']['maximum'] == 1750
assert result['client']['early_idle'] == 300
bad = [(a, other) for other in (
    a, b.replace('11,21,', '11,20,'), b.replace('11,21,', '10,21,'),
    b.replace('11,21,31', '11,21,30'), b.replace('101000,', '100749,'),
    b.replace('101200,', '100199,'), b.replace('300,Copy', '300,Skip'),
    b.replace('299,Copy', '298,Copy'), b[:b.rfind('\n', 0, -1)])]
bad += [
    (a, b.replace('11,21,32', '11,21,31')),  # only one output
    (a, b.replace('11,21,31,3,', '11,21,33,3,')),  # third output
    (a, b.replace('11,21,32,4,', '11,21,31,4,')),  # stale output
    (a.replace('10,20,30,4,', '10,20,33,4,'), b),
    (a, b.replace('11,21,', '20,21,')),  # window aliases event selector
    (a, b.replace('11,21,31', '11,21,10')),  # output aliases window
    (a, b.replace(',0,,\n', ',1,,\n', 1)),  # stray timing target
    (a, series(1, audio=True)),
    (a.replace('140200,3,', '101199,3,'), b),  # reversed cross-stream UST
    (a.replace('140200,3,', '140200,1,'), b),  # reversed cross-stream MSC
]
count = 0
for left, right in bad:
    assert (left, right) != (a, b)
    try:
        join['join'](left, right)
    except ValueError:
        count += 1
if sys.argv[1:]:
    print(f'Baseline validator accepted {len(bad)-count}/{len(bad)} changed traces')
    assert count == 9
else:
    assert count == len(bad)
    print(f'Present pairing 300 synthetic frames with early Idle, {count} bad traces rejected')
