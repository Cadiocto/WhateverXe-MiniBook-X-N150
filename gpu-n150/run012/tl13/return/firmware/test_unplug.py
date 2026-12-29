# SPDX-License-Identifier: MIT
"""Replay an unplug log, mutate media, boot identity and firmware continuity."""
import copy
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import unplug
from persistent import require
import review as rv


def exercise(rows):
    summary=unplug.check(rows)
    cases=0
    def reject(item):
        nonlocal cases
        try:
            unplug.check(item)
        except ValueError:
            cases+=1
            return
        raise AssertionError('false acceptance')
    def alter(i, **kwargs):
        item=copy.deepcopy(rows)
        item[i].update(kwargs)
        reject(item)
    for i,row in enumerate(rows):
        reject(rows[:i]+rows[i+1:])
        for key in row:
            alter(i,**{key:'invalid'})
        alter(i,blocks=float(row['blocks']))
        alter(i,drives={'fixed':rows[3]['drives']['disk0']})
    for i in (5,6):
        alter(i,drives=rows[3]['drives'],blocks=4)
        alter(i,drives=rows[0]['drives'],blocks=4)
        alter(i,path=rows[3]['path'])
        alter(i,before=rows[0]['before'])
        alter(i,after=rows[0]['before'])
        alter(i,current=rows[3]['current'],marker=rows[3]['marker'])
        alter(i,route='0'*64 if rows[i]['route']!='0'*64 else 'f'*64)
    item=copy.deepcopy(rows)
    for row in item[5:]:
        row['drives']['fixed']=rows[3]['drives']['disk0']
    reject(item)
    item=copy.deepcopy(rows)
    item[4]['after']=item[5]['before']=rows[0]['before']
    reject(item)
    print(f'Rejected {cases} altered unplug reports.',summary)


def verify(path):
    data=[rv.obj(line) for line in path.read_bytes().splitlines()]
    require(len(data)==len(unplug.SEQUENCE)+1 and
            json.dumps(unplug.check(data[:-1]),sort_keys=True)==json.dumps(data[-1],sort_keys=True),
            'summary')
    exercise(data[:-1])


if __name__=='__main__':
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('unplug.log'))
