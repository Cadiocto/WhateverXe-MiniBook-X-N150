# SPDX-License-Identifier: MIT
import copy
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dual


def exercise(rows):
    summary = dual.check(rows)
    cases = 0

    def reject(item):
        nonlocal cases
        try:
            dual.check(item)
        except (ValueError, AssertionError, RuntimeError, SystemExit):
            cases += 1
            return
        raise AssertionError('false acceptance')
    for i,row in enumerate(rows):
        reject(rows[:i]+rows[i+1:])
        for key in row:
            broken = copy.deepcopy(rows)
            broken[i][key] = 'invalid'
            reject(broken)
    broken = copy.deepcopy(rows)
    for i in (3,4):
        n = summary['stock']
        broken[i].update(current=n,marker=f'TL13-TRIAL-{n:04X}-END')
    reject(broken)
    for k in ('slot','stock','route','before','after'):
        broken = copy.deepcopy(rows)
        broken[4][k] = 'a'*64 if rows[4][k]!='a'*64 else 'b'*64
        reject(broken)
    print('Rejected',cases,'modified reports.',summary)


if __name__=='__main__':
    if len(sys.argv)>1:
        data = [json.loads(x) for x in Path(sys.argv[1]).read_text().splitlines()]
        dual.require(dual.check(data[:-1])==data[-1],'summary')
        exercise(data[:-1])
    else:
        def make(i,m,o):
            n = dict(stock=2,trial=1,early=None)[o]
            return dict(id=i,medium=m,expected=o,current=n,stock='1'*64,
                        slot=('2' if m=='trial' else '3')*64,route='4'*64,
                        before=('5' if not i else '6')*64,after='6'*64,
                        marker=f'TL13-{o.upper()}-{n:04X}-END' if n else None)
        exercise([make(i,m,o) for i,(m,o) in enumerate(dual.SEQUENCE)])
