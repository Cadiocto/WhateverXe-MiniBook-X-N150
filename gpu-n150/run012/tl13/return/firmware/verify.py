# SPDX-License-Identifier: MIT
"""Reproduce the two EFI marker matrices from the original #1 archive as data."""
from pathlib import Path
import json
import sys
import zipfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
sys.path.insert(0,str(HERE))
import dual
import test_dual
import review as rv
from review import require

RUN = 52468080404
ID = 18123215615
HEAD = 'ec60395fd8804c74e95026fce4423d9443101451'
DIGEST = '58b9af9e34d49c435a59d47de03261d978e9a307792ae3e115e1793b1567b1d0'


def verify(directory):
    meta, = rv.obj((directory/'artifacts.json').read_bytes())['artifacts']
    wf = meta['workflow_run']
    path = directory/f'{ID}.zip'
    require(wf['head_sha']==HEAD and wf['head_branch']==rv.BRANCH and
            wf['repository_id']==wf['head_repository_id']==rv.REPO_ID and
            wf['id']==RUN and meta['name']==f'TL13-EFI-{RUN}-1' and meta['id']==ID
            and meta['expired'] is False and meta['digest']=='sha256:'+DIGEST and
            path.stat().st_size==meta['size_in_bytes'] and rv.file_digest(path)==DIGEST,'identity')
    root = 'gpu-n150/run012/tl13/return/firmware/'
    req = root+'request.txt'
    parent = rv.git(REPO,'rev-parse',HEAD+'^').decode().strip()
    require(rv.git(REPO,'diff','--name-only',parent,HEAD).decode().splitlines()==[req] and
            rv.git(REPO,'show',HEAD+':'+req)==(parent+'\n').encode(),'isolated request')
    with zipfile.ZipFile(path) as z:
        require(rv.inventory(z)=={'legacy.log','dual.log','check.log','input','packages','source.sha256'}
                and not z.testzip(),'members')
        require(rv.read(z,'input')==rv.git(REPO,'rev-parse',HEAD,HEAD+'^',HEAD+'^{tree}'),'source')
        files = ['dual.py','marker.c','test_dual.py','rehearse.py','../persistent.py']
        lines = []
        for f in files:
            name = (HERE/f).resolve().relative_to(REPO).as_posix()
            lines.append(rv.sha(rv.git(REPO,'show',HEAD+':'+name))+'  '+root+f+'\n')
        require(''.join(lines).encode()==rv.read(z,'source.sha256'),'sources')
        data = [json.loads(x) for x in rv.read(z,'dual.log').splitlines()]
        summary = dual.check(data[:-1])
        require(summary==data[-1], 'dual summary')
        test_dual.exercise(data[:-1])
        legacy = rv.read(z,'legacy.log').splitlines()
        require(len(legacy)==9 and legacy[-1].startswith(b'PASS 8 OVMF TCG pre-kernel'), 'legacy')
        before = None
        routes = set()
        for raw,mode in zip(legacy,('stock','early','stock','trial','stock','empty','stock','stock')):
            row = json.loads(raw)
            require(row['stage']==mode and row['boot_current']==(1 if mode in ('stock','trial') else None)
                    and row['unchanged_stock'] is True and row['trial_excluded'] is True,'legacy row')
            require(row['vars_before']==(before or data[0]['before']),'legacy vars')
            before = row['vars_after']
            routes.add(row['route'])
        require(len(routes)==1 and data[0]['route'] not in routes,'route comparison')
        print('Verified both matrices. Marker tests only, 7+8 starts. No guest OS or laptop.')
        return rv.read(z,'dual.log')


if __name__=='__main__':
    data = verify(Path(sys.argv[1]))
    if len(sys.argv)>2:
        require(data==Path(sys.argv[2]).read_bytes(),'different local record')
