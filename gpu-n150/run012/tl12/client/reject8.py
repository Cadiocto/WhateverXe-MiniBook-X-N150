# SPDX-License-Identifier: MIT
"""Reproduce the exact OI #8 packaging refusal on archived bytes without loading a DSO."""
from pathlib import Path
import hashlib
import json
import re
import subprocess as sp
import sys
import tempfile
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import review as client

HEAD='68073691930c0f694ef62f1b8da4a0d74c92038b'
RUN=52274230505


def check(folder, profile):
    index=json.loads((folder/'artifacts.json').read_bytes())['artifacts']
    for kind in ('native','evidence'):
        name=f'TL11-{profile}-{kind}-{RUN}-1'
        rows=[r for r in index if r['name']==name]
        client.require(len(rows)==1 and rows[0]['workflow_run']['head_sha']==HEAD,'wrong run')
        a=rows[0]
        path=folder/(str(a['id'])+'.zip')
        h=hashlib.sha256(path.read_bytes()).hexdigest()
        client.require(a['digest']=='sha256:'+h and path.stat().st_size==a['size_in_bytes'],'digest')
        print(h,path.name,name)
    with zipfile.ZipFile(path) as z:
        def read(n):
            return z.read('client/'+n)
        client.require(z.read('run.txt').splitlines()[:4]==[HEAD.encode(),str(RUN).encode(),
            b'1',profile.encode()],'run identity')
        client.require(z.read('guest-a01.exit').split()[:2]==[b'check3-client',b'1'] and
            z.read('check3-client.stderr').strip().endswith(b'ValueError: client isolation'),
            'different failure')
        with tempfile.TemporaryDirectory() as td:
            elf=Path(td)/'capture.so'
            elf.write_bytes(read('qualification-capture.so'))
            text=sp.check_output(['readelf','-W','-d','--dyn-syms',elf],text=True)
        for tag in ('RPATH','RUNPATH'):
            client.require(re.search(r'\('+tag+r'\).*?\[/usr/gcc/14/lib/amd64\]',text),tag)
        client.require(not re.search(r'\(TEXTREL\)|__wrap_|save_fixture|capture_data|n150_iris_check3_v1',text),
                       'unrelated fixture or text relocation')
        try:
            client.verify(read)
        except ValueError as e:
            client.require(str(e)=='client isolation','different reviewer refusal')
        else:
            raise ValueError('bad DSO accepted')
        print(read('elf.sha256').decode().strip())
        print(read('abi.txt').decode().strip())
        print('16+14 synthetic tests complete. RPATH and RUNPATH /usr/gcc/14/lib/amd64 refused.')


if __name__=='__main__':
    for profile in ('paired','stock'):
        check(Path(sys.argv[1]),profile)
