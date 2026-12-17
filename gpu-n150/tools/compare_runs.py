"""Compare two extracted GPU evidence directories (Python 3.9+)."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys

gpu=Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()
def inv(path):
    return {p:h for h,p in [l.split('  ',1) for l in path.read_text().splitlines()]}

def check(path):
    sp.run([sys.executable, '-B', gpu/'ci/verify.py', 'SHA256SUMS.txt'],
           cwd=path, stdout=sp.DEVNULL, check=True)
    manifest=json.loads((path/'manifest.json').read_text())
    if manifest['REF']!='refs/heads/agent/oi-intel-n150-gpu':
        raise ValueError('Wrong branch')
    return {k:manifest[k] for k in ['SHA','RUN_ID','RUN_ATTEMPT','request']}


def compare(a,b):
    results={'inputs':[check(a),check(b)]}
    left,right=results['inputs']
    if left['RUN_ID']==right['RUN_ID']:
        raise ValueError('Two independent workflow runs are required')
    for name in ('original','sdk','objects','proto','mapfiles'):
        x,y=[inv(d/(name+'.sha256')) for d in [a,b]]
        diffs=sorted(k for k in x.keys()&y.keys() if x[k]!=y[k])
        results[name]=dict(counts=[len(x),len(y)],removed=len(x.keys()-y.keys()),added=len(y.keys()-x.keys()),
                           unchanged=len(x.keys()&y.keys())-len(diffs),changed=len(diffs),first_changed_paths=diffs[:16])
    results['same_file_contents']={k:sha((a/k).read_bytes())==sha((b/k).read_bytes())
      for k in ['ddi-abi-0.tsv','probe.d','facade-sdk.out','effective-ddi.mapfile','uapi-gcc.out','generated/target/check/facade-gcc.out',
        'Cargo.lock','build-std.lock','vendor-content.json','headers-used.txt','providers.tsv','packages.txt','x86_64-illumos-kmod.json',
        'sdk.sha256','gate-generated.sha256','vm-image.sha256'] if (a/k).exists() and (b/k).exists()}
    results['exports']={}
    for x in sorted(a.glob('*-exports.txt')):
        xs,ys=[set(p.read_text().splitlines()) for p in [x,b/x.name]]
        results['exports'][x.name]={'removed':len(xs-ys),'added':len(ys-xs)}
    pm,qm=[json.loads(sp.check_output([sys.executable,'-B',gpu/'ci/providers.py',d]))['modules'] for d in [a,b]]
    p,q=[json.loads((d/'inspection.json').read_text()) for d in [a,b]]
    expected={'drm_core','linuxkpi','drm_helpers','drm_kms','headless','display'}
    for modules in (p,q):
        if set(modules)!=expected or not all(m.get('sha256') for m in modules.values()):
            raise ValueError('Missing required ELF fingerprints')
    elf={}
    for m in p:
        rx,ry=[(d/m/'elfdump-r.txt').read_text().splitlines() for d in [a,b]]
        elf[m]={'same_elf_bytes':p[m]['sha256']==q[m]['sha256'],
                'changed_position_lines':sum(j!=k for j,k in zip(rx,ry))+abs(len(rx)-len(ry)),
                'same_relocation_multiset':collections.Counter(rx)==collections.Counter(ry),
                'same_chosen_providers':pm[m]['symbols']==qm[m]['symbols'],
                'same_nm':(a/m/'nm.txt').read_bytes()==(b/m/'nm.txt').read_bytes(),
                'same_imports':(a/(m+'-imports.txt')).read_bytes()==(b/(m+'-imports.txt')).read_bytes()}
    results['ELF']=elf
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('left',type=Path)
    parser.add_argument('right',type=Path)
    parser.add_argument('--require-identical-modules',action='store_true',
                        help='compare binaries and object inventories within the same SDK')
    args=parser.parse_args()
    report=compare(args.left,args.right)
    print(json.dumps(report,indent=2))
    required=['same_relocation_multiset','same_chosen_providers','same_nm','same_imports']
    if args.require_identical_modules:
        required.append('same_elf_bytes')
    same=all(v[key] for v in report['ELF'].values() for key in required)
    if args.require_identical_modules:
        obj=report['objects']
        same=same and 0<obj['unchanged']==obj['counts'][0]==obj['counts'][1]
        for name in ('sdk.sha256','effective-ddi.mapfile','Cargo.lock','x86_64-illumos-kmod.json'):
            same=same and report['same_file_contents'].get(name,False)
    if not same:
        raise SystemExit(1)
