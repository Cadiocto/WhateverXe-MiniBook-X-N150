# SPDX-License-Identifier: MIT
"""Run python3 -IB audit_loss.py /path/to/trace.sh-output/tl13/media"""
import csv, io, runpy, sys
from pathlib import Path
from itertools import product, groupby
if not __debug__: raise RuntimeError("Run without -O")

base = Path(sys.argv[1])
check = runpy.run_path(str(base / 'account.py'))['account']
read = lambda name: list(csv.DictReader((base / name).read_text('ascii').splitlines()))
events, counts = read("account.csv"), read("events.csv")
assert len(events) == len(counts) == 6

def emit(rows):
    out = io.StringIO()
    write = csv.DictWriter(out, fieldnames=list(rows[0]))
    write.writeheader()
    write.writerows(rows)
    return out.getvalue()

ok = refused = 0
for skip in product(range(2), repeat=6):
    trace = emit([dict(e, mode='Skip' if s else 'Copy') for e,s in zip(events, skip)])
    for pre in range(7):
        bound = int(events[pre-1]['audio_pts_us']) if pre else 0
        side = [dict(c, skip=str(s), total_skip=str(sum(skip)), total_dropped=str(2*bool(pre)),
                     dropped=str(2*int(bool(pre) and pre<=i)), max_drop_late_us=str(bound))
                for i,(c,s) in enumerate(zip(counts, skip), start=1)]
        summary = check(trace, emit(side))
        assert summary['hardware'] == summary['scanout'] == 'UNVERIFIED'
        # Compute explicit frame history independently of the validator.
        history = ''.join('L' * (2*(i==pre)+r) + ('L' if s else 'P')
                      for i,(s,r) in enumerate(zip(skip, [0,1,0,0,3,0]),start=1))
        runs = [len(list(g)) for k,g in groupby(history) if k=='L']
        expected = (len(history),history.count('P'),sum(runs),len(runs),max(runs))
        assert tuple(summary['account'][k] for k in ('eligible','completed_non_skip',
                 'total_lost','loss_runs','longest_loss')) == expected
        ok += 1
        invalid = emit([dict(c, max_drop_late_us=str(bound+1)) for c in side])
        try: check(trace, invalid)
        except ValueError as ex:
            assert ('pre-VPP peak' in str(ex))
            refused += 1
        else: raise AssertionError((skip,pre))
assert ok == refused == 448
print('PASS 64 Skip masks x 7 pre-VPP positions. %d exact loss histories, %d peak +1us rejected.' % (ok, refused))
