# SPDX-License-Identifier: MIT
import runpy
from pathlib import Path

join = runpy.run_path(str(Path(__file__).with_name('join.py')))
fields = join['tools']['FIELDS']


def series(k):
    rows = [fields]
    for i in range(300):
        start = 100000 + i*40000 + k*1000
        rows.append(f'{10+k},{20+k},{30+k},{i+1},Copy,{start},{start+750},'
                    f'{start+500},{start+200},{2*i+k+1},0,,')
    return '\n'.join(rows)+'\n'


a, b = series(0), series(1)
result = join['join'](a, b)
assert result['input_submit_to_output_complete_us']['maximum'] == 1750
assert result['client']['early_idle'] == 300
for other in (a, b.replace('11,21,31', '11,20,31'), b.replace('11,21,31', '10,21,31'),
              b.replace('11,21,31', '11,21,30'), b.replace('101000,', '100749,'),
              b.replace('101200,', '100199,'), b.replace('300,Copy', '300,Skip'),
              b.replace('299,Copy', '298,Copy'), b[:b.rfind('\n', 0, -1)]):
    try:
        join['join'](a, other)
    except ValueError:
        continue
    raise AssertionError('bad pair accepted')
print('Present pairing 300 synthetic frames with early Idle, 9 bad traces rejected')
