#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Cross-check the original Mesa CPU artifact, never a hardware proof."""
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'tl11/package'))
import review as rv
from review import require

RUN = 52279534690
HEAD = 'b9aa7744332c67367f441bda19250ee266c7aaf9'
DIGEST = '561d53a928a8bedc7aa770eef66add82707fe11edfc7af6816100719c57b1d1a'


def compare(rows, ref):
    shot, = (rv.obj(s.split(' ',1)[1].encode()) for s in rows if s.startswith('SHIM_INVENTORY '))
    require(shot=={k:ref[k] for k in ('objects','pages','batch_bytes','source','sha256')},
            'different snapshot')
    require(shot['source']=='CPU shim only' and shot['pages']==725 and
            len(shot['objects'])==9 and shot['batch_bytes']==768 and
            rows.count(shot['sha256']+'  /tmp/iris-work/replay/observed.bin')==1, 'measurement')
    expected=[(o['index'],o['pages'],o['role']) for o in shot['objects'] if o['writable']]
    require(expected==[(3,3,'target'),(8,1,'iris')], 'unexpected writers')
    writers = [s for s in rows if s.startswith('CPU writer ')]
    require(writers==['CPU writer index=3 role=target','CPU writer index=8 role=fine-fence']*2,
            'different writer or missing refusal path')
    require(rows.count('CPU shim matched 9 pinned VMA ranges, 768 bytes. Emission refused.')==4 and
            rows.count('CPU shim client primary=10 provider=61 cleanup=61 sent=1 jobs=1 ends=1')==2 and
            rows.count('CPU shim client primary=10 provider=1 cleanup=61 sent=1 jobs=0 ends=1')==2,
            'incomplete replay')
    require(rows[-1]=='CPU replay byte match. Both writers identified. No GPU execution.',
            'missing comparison')
    return dict(observed_sha256=shot['sha256'],pages=725,objects=9,write_indexes=[3,8],
                data_pages=3,fine_fence_pages=1,request_byte_match=True,hardware='NOT TESTED')


def verify(path):
    head = rv.git(HERE, 'rev-parse',HEAD,HEAD+'^').decode().splitlines()
    request = 'gpu-n150/run012/tl12/iris/request.txt'
    require(rv.git(HERE,'diff','--name-only',head[1],HEAD).decode().splitlines()==[request]
            and rv.git(HERE,'show',HEAD+':'+request)==(head[1]+'\n').encode(), 'request')
    require(path.name=='18043267034.zip' and rv.file_digest(path)==DIGEST,'original artifact')
    ref = rv.obj((HERE.parent/'evidence/iris-2.json').read_bytes())
    with zipfile.ZipFile(path) as z:
        require(rv.read(z,'input').decode().splitlines()==head and
                rv.read(z,'mesa').decode().splitlines()==ref['mesa'], 'pinned sources')
        rows = rv.read(z,'iris.log').decode().splitlines()
    doc=compare(rows,ref)
    bad = 0
    for i,line in enumerate(rows):
        if line.startswith(('SHIM_INVENTORY ', 'CPU writer ', 'CPU shim matched 9 pinned',
                            'CPU shim client primary=', 'CPU replay byte match.',ref['sha256'])):
            try:
                compare(rows[:i]+rows[i+1:],ref)
            except ValueError:
                bad+=1
            else:
                raise ValueError('omission accepted')
    require(bad==15,'incomplete negative tests')
    return dict(run=RUN,attempt=1,commit=HEAD,parent=head[1],artifact=path.name,
                sha256=DIGEST,rejected_omissions=bad,**doc)


if __name__ == '__main__':
    print(rv.encode(verify(Path(sys.argv[1]))).decode(),end='')
