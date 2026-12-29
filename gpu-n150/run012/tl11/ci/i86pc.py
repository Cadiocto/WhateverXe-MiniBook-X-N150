"""Restrict a reviewed native artifact to the i86pc/amd64 SDK selection."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile

PROVIDERS={
    'rootnex':'platform/i86pc/kernel/drv/amd64/rootnex',
    'npe':'platform/i86pc/kernel/drv/amd64/npe',
    'unix':'platform/i86pc/kernel/amd64/unix',
    'gfx_private':'platform/i86pc/kernel/misc/amd64/gfx_private',
    'genunix':'kernel/amd64/genunix',
    'specfs':'kernel/fs/amd64/specfs',
    'vgatext':'kernel/drv/amd64/vgatext',
    'iommulib':'kernel/misc/amd64/iommulib',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size>0,str(path))
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def select(sdk):
    root=sdk/'providers'
    require(not root.is_symlink() and {p.name for p in root.iterdir()}==set(PROVIDERS),
            'unexpected kernel providers')
    paths={}
    rows=(sdk/'providers.tsv').read_text().splitlines()
    for row in rows:
        name,src,sha=row.split('\t')
        require(name not in paths and PROVIDERS.get(name)==src,'unexpected kernel path '+src)
        require(sha==digest(root/name),'kernel provider hash '+name)
        paths[name]={'path':src,'sha256':sha}
    require(set(paths)==set(PROVIDERS),'incomplete kernel inventory')
    return paths


def publish(profile,out):
    require(profile in ('paired','stock'),'unknown profile')
    receipt=json.loads((out/'source-proof/profile.json').read_text())
    require(receipt['profile']==profile and receipt['gate_files_checked'],'profile receipt')
    result={'platform':'i86pc','isa':'amd64','profile':profile,'gate':receipt['pin'],
            'providers':select(out/'shared/sdk'),'modules':{},'hardware_tested':False}
    for label in ('A0','A1'):
        result['modules'][label]={name:digest(out/label/'modules'/name) for name in
            ('linuxkpi','drm_core','drm_helpers','drm_kms','headless','display')}
    with (out/'TARGET.json').open('x') as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write('\n')
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import external_sdk
    external_sdk.host(out.parent,profile)
    print(profile,'i86pc/amd64 native inventory verified, no activation')


def test():
    with tempfile.TemporaryDirectory() as tmp:
        sdk=Path(tmp)
        root=sdk/'providers'
        root.mkdir()
        rows=[]
        for name,path in PROVIDERS.items():
            (root/name).write_text(name)
            rows.append(f'{name}\t{path}\t{digest(root/name)}\n')
        base=''.join(rows)
        manifest=sdk/'providers.tsv'
        manifest.write_text(base)
        select(sdk)
        for modified in (base.replace('i86pc','i86xpv',1),base+rows[0],
                         ''.join(rows[1:]),base.replace('amd64','i386',1),
                         base.replace(digest(root/'npe'),'0'*64)):
            manifest.write_text(modified)
            try:
                select(sdk)
            except ValueError:
                continue
            raise ValueError('invalid native archive accepted')
        print('i86pc/amd64 provider inventory and five negative controls passed')


if __name__=='__main__':
    if sys.argv[1:]==['--test']:
        test()
    else:
        publish(sys.argv[1],Path(sys.argv[2]))
