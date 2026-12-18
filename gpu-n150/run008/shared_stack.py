"""Reconcile recorded library identities across disposable guests. No loader calls."""
from pathlib import Path
import json
import re
import sys
import desktop
from desktop import require

PARTS=('libdrm','libva','va_x11','gmmlib')
NAMES={'libdrm.so.2','libva.so.2','libva-drm.so.2','libva-x11.so.2',
       'libva-glx.so.2','libigdgmm.so.12'}


def paths(log,objects):
    fields=re.findall(r'^\s*\[\d+\]\s+(NEEDED|SONAME|RUNPATH)\s+0x[\da-f]+\s+(\S+)$',log,re.M)
    needed=[]
    soname=None
    result={}
    for kind,value in fields:
        if kind=='NEEDED':
            require(soname is None,'out of order')
            needed.append(value)
        elif kind=='SONAME':
            require(soname is None and value in objects and value not in result,'unique SONAME')
            require(needed==objects[value]['needed'],'provider dependencies')
            soname=value
        else:
            require(soname and all(value.split(':')),'missing or empty search path')
            result[soname]=value.split(':')
            soname=None
            needed=[]
    require(result.keys()==objects.keys() and soname is None and not needed,'library set')
    return result


def compare(prior,guests):
    base=json.loads((prior/'components.json').read_text())
    reference={}
    observed={}
    gl={}
    for key in PARTS:
        ref=base[key]['objects']
        rpaths=paths((prior/('build-'+key+'.log')).read_text(),ref)
        for lib,item in ref.items():
            reference[lib]={**item,'runpath':rpaths[lib]}
    require(set(reference)==NAMES,'F03 baseline')
    for stage,ev in sorted(guests.items()):
        trials=json.loads((ev/'r8-trials.json').read_text())
        for key in PARTS:
            if key not in trials or trials[key]['status']!='PASS':
                continue
            row,log=desktop.read(ev,key)
            current=row['objects']
            p=paths(log,current)
            if key=='va_x11':
                versions=re.findall(r'^Run-time dependency gl found: YES (\S+)$',log,re.M)
                require(versions==['21.3.9'],'VA GLX dependency changed')
                gl[stage]=versions[0]
            for lib,meta in current.items():
                original=reference[lib]
                require(all(meta[k]==original[k] for k in ('symbol','needed')),'ELF contract')
                first=observed.setdefault(lib,dict(sha256=meta['sha256'],runpath=p[lib],
                    stages=[],F03_digest_equal=meta['sha256']==original['sha256'],
                    F03_path_equal=p[lib]==original['runpath']))
                require(first['sha256']==meta['sha256'] and first['runpath']==p[lib],
                        'inconsistent library across guests')
                first['stages'].append(stage)
    require(set(observed)==NAMES and observed['libdrm.so.2']['F03_digest_equal'],'common DRM')
    require('R8-S06' in observed['libdrm.so.2']['stages'] and gl and 'R8-S06' not in gl,
            'scope separation')
    require('/usr/lib/mesa/amd64' in observed['libva-glx.so.2']['runpath'],'system Mesa path')
    return dict(libraries=observed,va_glx_gl=gl,combined_runtime='NOT TESTED')


if __name__=='__main__':
    guests={p.parent.name[:6]:p.parent for p in Path(sys.argv[2]).glob('R8-S*/r8-trials.json')}
    print(json.dumps(compare(Path(sys.argv[1]),guests),indent=2))
