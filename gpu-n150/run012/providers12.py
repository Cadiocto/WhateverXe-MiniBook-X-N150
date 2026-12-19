"""Rebind N02's external paths to the same VM image. Local IPS only."""
from pathlib import Path
import subprocess as sp,json
from git11 import sha,read,require
PATHS=Path(__file__).with_suffix('.json')


def record(ev):
    providers={}
    wanted={}
    for path in read(PATHS):
        p=Path(path)
        require(p.is_absolute() and p.parts[1] in ('usr','lib') and '..' not in p.parts,'dep path')
        f=p.resolve(strict=True)
        require(f.is_file() and f.parts[1] in ('usr','lib'),'private image')
        key=str(f).lstrip('/')
        providers[path]=dict(file=str(f),sha256=sha(f),bytes=f.stat().st_size,owners=[])
        wanted.setdefault(key,[]).append(providers[path])
    fonts={}
    try:
        # Without -r, pkg contents reads installed manifests exclusively.
        with (ev/'ips-owners.log').open('wb') as log:
            out=sp.run(['pkg','contents','-H','-t','file','-o','path,pkg.name'],
                       stdout=sp.PIPE,stderr=log,text=True,timeout=140)
            rc=out.returncode
            for line in out.stdout.splitlines():
                cols=line.rsplit(None,1)
                if len(cols)!=2:continue
                key,owner=cols
                for item in wanted.get(key,[]):item['owners'].append(owner)
                if key.lower().endswith(('.ttf','.otf','.pcf','.pcf.gz')) and key.startswith('usr/'):
                    fonts.setdefault(owner,[]).append(key)
    except sp.TimeoutExpired:rc=124
    result=dict(files=providers,fonts=fonts,rc=rc,packages=sha(ev/'packages-before.txt'))
    (ev/'providers12.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
