# SPDX-License-Identifier: MIT
"""Observe upstream Iris flushes. Require an actual observation for every phase."""
from pathlib import Path
import re
import sys

PHASES = [f'{i} {op}' for i in range(2) for op in ('render','compute')]


def check(lines):
    def require(ok):
        if not ok:
            raise ValueError('incomplete or inconsistent Iris trace')
    require(lines and lines[0].startswith('RENDERER Mesa Intel(R) '))
    require(lines[-1] == 'END released=1')
    index, phase, hit, pending = 0, -1, False, None
    counts = []
    for line in lines[1:-1]:
        if line.startswith('PHASE '):
            require(not pending and (hit or phase == -1))
            phase += 1
            require(phase < len(PHASES) and line == 'PHASE '+PHASES[phase])
            hit = False
        elif line.startswith('IRIS '):
            require(not pending and phase >= 0)
            pending = re.fullmatch(r'IRIS kind=(render|compute|copy) ice=1 ctx=([1-9]\d*) bos=([1-9]\d*) wa=([01]) write=([01])',line)
            require(pending and pending[5] <= pending[4])
        else:
            index += 1
            rec = re.fullmatch(r'SHIM index=(\d+) open=1 ctx=(\d+) bos=(\d+) fences=(\d+)',line)
            require(rec and pending and int(rec[1])==index and index<=32 and
                    rec[2]==pending[2] and rec[3]==pending[3] and int(rec[3])<=512)
            if PHASES[phase].endswith(pending[1]):
                hit = True
            counts.append((phase,pending[1],int(pending[4]),int(pending[5])))
            pending = None
    require(phase==3 and hit and not pending)
    return counts


def verify(text):
    lines = [s[10:] for s in text.splitlines() if s.startswith('TL13_PAIR ')]
    rows = check(lines)
    for i in range(len(lines)):
        try:
            check(lines[:i]+lines[i+1:])
        except ValueError:
            continue
        raise ValueError('accepted missing record')
    print('CPU no-op only, 2 render/compute pairs. Phase, batch, workaround present, writable:',rows)
    print('Rejected',len(lines),'missing records. No GPU execution or completion.')


if __name__ == '__main__':
    verify(Path(sys.argv[1]).read_text())
