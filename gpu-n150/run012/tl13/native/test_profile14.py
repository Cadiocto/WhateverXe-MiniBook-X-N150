#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Recreate trigger script manifests only. No driver build or guest execution."""
from pathlib import Path
import os
import subprocess as sp
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import profile14 as p
from profile14 import require,rv


def generate(repo,head,profile):
    require(head in (p.HEAD,p.adln.HEAD) and profile in rv.PROFILES,'trigger or profile')
    # Only the two known, reviewed Git trees. Never execute evidence bytes.
    data=rv.git(repo,'archive',head,'gpu-n150/ci','gpu-n150/run012/tl10/first',
                'gpu-n150/run012/tl11','gpu-n150/run012/tl12')
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        sp.run(['tar','-x'],cwd=root,input=data,check=True)
        sp.run(['bash','gpu-n150/run012/tl11/ci/runtime.sh',profile],cwd=root,
               env={**os.environ,'LC_ALL':'C'},stdout=sp.DEVNULL,check=True)
        ci=root/'oi-tl11/ci'
        require((ci/'profile.txt').read_text()==profile+'\n','generated profile')
        rows=[rv.sha(f.read_bytes())+'  '+str(f.relative_to(root))+'\n'
              for suffix in ('py','sh') for f in sorted(ci.glob('*.'+suffix))]
        return ''.join(rows).encode(),(ci/'client-src.sha256').read_bytes()


def exercise(archives):
    repo=HERE.parents[3]
    src,_=rv.source(repo,p.adln.HEAD,p.adln.HEAD)
    index=rv.obj((archives/'artifacts.json').read_bytes())
    records=rv.lookup(index,archives,src,p.adln.RUN,1)
    for profile in rv.PROFILES:
        def archive(role):
            return archives/(str(records[profile+'/'+role]['id'])+'.zip')
        baseline=generate(repo,p.adln.HEAD,profile)
        with zipfile.ZipFile(archive('evidence')) as e,zipfile.ZipFile(archive('native')) as n:
            rv.identities(src,profile,p.adln.RUN,1,e)
            rv.verify_pair(e,n)
            require(baseline==(rv.read(e,'scripts.sha256'),rv.read(e,'client/inputs.sha256')),
                    'wrong #13 original scripts or client')
        old,previous=baseline
        scripts,client=generate(repo,p.HEAD,profile)
        row=p.receipts(scripts,client)
        require(len(rv.checksums(old))==53 and row['scripts']==54,'script count')
        lines=scripts.splitlines(keepends=True)
        require(p.receipts(b''.join(reversed(lines)),client)['scripts']==54,'order dependence')
        bad=[(old,client),(scripts,previous),(scripts,client+b'\n'),
             (scripts+lines[0],client)]
        for line in lines:
            wrong=(b'1' if line.startswith(b'0') else b'0')+line[1:]
            bad.append((scripts.replace(line,wrong),client))
            bad.append((scripts.replace(line,b''),client))
        for pair in bad:
            try:
                p.receipts(*pair)
            except ValueError:
                continue
            raise ValueError('accepted changed script or client manifest')
        print(profile,'#13 original GitHub manifests reproduced, #14 local runtime',
              row,'rejections',len(bad))
    print('Local staging only. No #14 VM or hardware verdict.')


if __name__=='__main__':
    exercise(Path(sys.argv[1]))
