# SPDX-License-Identifier: MIT
"""Companion to the eight unchanged SDK providers. No install or activation."""
from pathlib import Path
import hashlib
import json
import struct
import sys
import zipfile

PIN='c893fd03ad8b8be59f62b9f3a1573835ff5b1b67'
PREFIX='c893-external/'
PATHS={
    'fs/fifofs':'kernel/fs/amd64/fifofs',
    'misc/acpica':'kernel/misc/amd64/acpica',
    'misc/pci_autoconfig':'kernel/misc/amd64/pci_autoconfig',
    'misc/pcie':'platform/i86pc/kernel/misc/amd64/pcie',
    'misc/pci_prd':'platform/i86pc/kernel/misc/amd64/pci_prd',
    'misc/busra':'kernel/misc/amd64/busra',
}
NEEDED={
    'fs/fifofs':[], 'misc/acpica':[], 'misc/busra':[],
    'misc/pci_autoconfig':['misc/pcie','misc/pci_prd'],
    'misc/pcie':['misc/acpica','misc/busra','misc/pci_prd'],
    'misc/pci_prd':['misc/acpica'],
}
CORE={
    'rootnex':'platform/i86pc/kernel/drv/amd64/rootnex',
    'npe':'platform/i86pc/kernel/drv/amd64/npe',
    'unix':'platform/i86pc/kernel/amd64/unix',
    'gfx_private':'platform/i86pc/kernel/misc/amd64/gfx_private',
    'genunix':'kernel/amd64/genunix',
    'specfs':'kernel/fs/amd64/specfs',
    'vgatext':'kernel/drv/amd64/vgatext',
    'iommulib':'kernel/misc/amd64/iommulib',
}


def require(ok,field):
    if not ok:
        raise ValueError(field)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()


def regular(root,name):
    f=root/name
    require(f.is_file() and not f.is_symlink() and f.resolve()==root.resolve()/name
            and 0<f.stat().st_size<=128*1024*1024,'regular SDK file '+name)
    return f.read_bytes()


def identity(profile,ev,primary,external):
    plan=json.loads(ev('profile.json'))
    require(profile in ('paired','stock') and plan['profile']==profile and
            plan['gate_files_checked'] is True and plan['pin']==PIN and
            ev('sdk-gate-commit.txt').decode().strip()==PIN,'SDK plan')
    return dict(schema='TL13-c893-external-1',profile=profile,pin=PIN,
                plan=sha(ev('profile.json')),sdk=sha(ev('sdk-files.sha256')),
                overlay=sha(ev('gate-tl11.diff')),primary=primary,external=external,
                hardware_tested=False,installable=False)


def capture(proto,evidence,profile):
    require(proto.is_dir() and proto.parts[-3:]==('gate','proto','root_i386')
            and not proto.is_symlink(),'private proto')
    folder=evidence/PREFIX
    folder.mkdir()
    primary={k:sha(regular(proto,p)) for k,p in CORE.items()}
    external={}
    for role,path in PATHS.items():
        data=regular(proto,path)
        dst=folder/Path(path).name
        dst.write_bytes(data)
        require(data==dst.read_bytes()==regular(proto,path),'SDK copy '+role)
        external[role]=dict(path=path,sha256=sha(data))
    # The unmodified stock profile legitimately has an empty gate-tl11.diff.
    manifest=identity(profile,lambda p:(evidence/p).read_bytes(),primary,external)
    (folder/'manifest.json').write_bytes(encode(manifest))
    print(profile,'captured six companion ELF files from the same private proto')


def paths():
    return {PREFIX+Path(x).name for x in PATHS.values()}|{PREFIX+'manifest.json'}


def compare(profile,ev,out):
    target=json.loads(out('TARGET.json'))
    require(target['profile']==profile and target['gate']==PIN and
            target['platform']=='i86pc' and target['isa']=='amd64' and
            target['hardware_tested'] is False,'target profile')
    core=target['providers']
    primary={k:sha(out('shared/sdk/providers/'+k)) for k in CORE}
    require(core=={k:dict(path=p,sha256=primary[k]) for k,p in CORE.items()},
            'changed primary provider bytes or paths')
    external={}
    for role,path in PATHS.items():
        data=ev(PREFIX+Path(path).name)
        require(len(data)>=64 and data[:7]==b'\x7fELF\2\1\1' and
                struct.unpack_from('<HHI',data,16)==(1,62,1),'amd64 ET_REL '+role)
        external[role]=dict(path=path,sha256=sha(data))
    require(len({v['sha256'] for v in external.values()}|set(primary.values()))==14,
            'duplicate kernel provider')
    expected=identity(profile,ev,primary,external)
    require(encode(expected)==ev(PREFIX+'manifest.json'),'companion SDK identity')
    return expected


def host(workspace,profile):
    evidence=workspace/'evidence'
    require({PREFIX+p.name for p in (evidence/PREFIX).iterdir()}==paths(),'SDK extra files')
    compare(profile,lambda p:(evidence/p).read_bytes() if p=='gate-tl11.diff' else regular(evidence,p),
            lambda p:regular(workspace/'outputs',p))
    print(profile,'6 external ELF64 files and 8 SDK identities match, no activation')


def inspect(rv,profile,ev,out):
    manifest=compare(profile,ev,out)
    require(CORE==rv.PROVIDERS,'original providers changed')
    tables={k:rv.inspect_elf(out('shared/sdk/providers/'+k),k) for k in CORE}
    for role,path in PATHS.items():
        table=rv.inspect_elf(ev(PREFIX+Path(path).name),role,sdk_child=True)
        require(sorted(table['deps'])==sorted(NEEDED[role]),'DT_NEEDED '+role)
        tables[role]=table
    links={}
    kernel=tables['unix']['exports']|tables['genunix']['exports']
    for name in ('npe','rootnex','specfs','gfx_private',*PATHS):
        row=tables[name]
        if name in CORE:
            rv.dependency_check(profile,name,row)
        unresolved={s for s in row['imports']-kernel if not s.startswith('__dtrace_probe_')
                    and s not in ('smap_disable','smap_enable')}
        used={}
        for dep in row['deps']:
            provider=tables[dep if dep in PATHS else dep.split('/')[-1]]
            covered=unresolved & provider['exports']
            if dep in ('misc/pcie','misc/acpica') and name in ('npe','rootnex'):
                require(covered<=provider['functions'],'external function placement')
            used[dep]=len(covered)
            unresolved-=covered
        require(not unresolved,'unresolved '+name+' '+repr(sorted(unresolved)))
        links[name]=used
    return dict(manifest=manifest,exports=links,runtime_abi='UNVERIFIED',
                rotfb='NOT_IN_GATE_SDK',state='HOLD')


def offline(profile,evidence,native):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'package'))
    import review as rv
    with zipfile.ZipFile(evidence) as e,zipfile.ZipFile(native) as n:
        rv.verify_pair(e,n)
        require({p for p in rv.inventory(e) if p.startswith(PREFIX)}==paths(),
                'archive companion inventory')
        return inspect(rv,profile,lambda p:rv.read(e,p),lambda p:rv.read(n,p))


if __name__=='__main__':
    if len(sys.argv)==5 and sys.argv[1]=='capture':
        capture(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
    elif len(sys.argv)==5 and sys.argv[1]=='verify':
        print(encode(offline(*sys.argv[2:])).decode(),end='')
    else:
        raise SystemExit('capture PROTO EVIDENCE PROFILE | verify PROFILE EVIDENCE.zip NATIVE.zip')
