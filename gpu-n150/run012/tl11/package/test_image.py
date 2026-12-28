# SPDX-License-Identifier: MIT
"""Use copies of all eight real SDK files to check offline image matching."""
import os
from pathlib import Path
import sys
import tempfile
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import image_check as ic
from image_check import rv


def test(path,digest):
    meta=rv.verify(path,digest)
    with zipfile.ZipFile(path) as z:
        targets={p:rv.obj(rv.read(z,f'profiles/{p}/TARGET.json')) for p in rv.PROFILES}
        gaps={p:ic.outstanding(z,p) for p in rv.PROFILES}
        for p in rv.PROFILES:
            with tempfile.TemporaryDirectory() as work:
                root=Path(work)
                def extract(profile,role):
                    dest=root/rv.PROVIDERS[role]
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(rv.read(z,f'profiles/{profile}/providers/{role}.elf'))
                    return dest
                for role in rv.PROVIDERS:
                    extract(p,role)
                fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
                try:
                    initial=ic.compare(fd,targets,gaps=gaps)
                    audit=initial['sdk_gap_check']
                    assert audit['deferred_by_krtld']=={'sdt':377,'smap':2}
                    assert not audit['no_direct_owner'] and audit['runtime_abi']=='UNVERIFIED'
                    required=audit['external_functions']
                    assert all(x['state']=='NO_ELF' for x in required.values())
                    assert {k:len(x['missing']) for k,x in required.items()}=={
                        'misc/pcie':27,'misc/acpica':2}
                    # Synthetic export lists exercise individual omissions,
                    # including a correct name exported by the wrong owner.
                    functions={k:set(x['missing']) for k,x in required.items()}
                    counters=0
                    for dep,names in functions.items():
                        other=next(k for k in functions if k!=dep)
                        for name in sorted(names):
                            changed={dep:names-{name},other:functions[other]|{name}}
                            audit=ic.check_exports(gaps[p],changed)['external_functions']
                            assert audit[dep]['missing']==[name]
                            assert audit[dep]['state']=='MISSING_FUNCTIONS'
                            assert audit[other]['state']=='FUNCTION_NAMES_ONLY'
                            counters+=1
                    extra=ic.check_exports(dict(gaps[p],vgatext=['missing']),functions)
                    assert extra['no_direct_owner']=={'vgatext':['missing']}
                    print(p, '377 SDT, 2 SMAP,', counters, 'misplaced exports detected (synthetic)')
                    assert initial['exact_profiles']==[p] and initial['provider_state']=='EXACT_PROVIDER_SET'
                    assert initial['state']=='HOLD' and not initial['installable']
                    assert initial['rotfb12']=='UNVERIFIED'
                    assert len(initial['external'])==4 and all(
                        x['state']=='UNVERIFIED' for x in initial['external'].values())
                    foreign='paired' if p=='stock' else 'stock'
                    changed=0
                    for role in rv.PROVIDERS:
                        if targets[p]['providers'][role]['sha256']==targets[foreign]['providers'][role]['sha256']:
                            continue
                        extract(foreign,role)
                        mixed=ic.compare(fd,targets,gaps=gaps)
                        assert mixed['provider_state']=='MIXED_OR_DIFFERENT'
                        assert mixed['sdk_gap_check'] is None
                        extract(p,role)
                        changed+=1
                    assert changed>1
                    f=root/rv.PROVIDERS['unix']
                    f.write_bytes(b'wrong')
                    assert ic.compare(fd,targets)['matches']['unix']==[]
                    f.unlink()
                    assert ic.compare(fd,targets)['unreadable']==['unix']
                    f.symlink_to(root/rv.PROVIDERS['genunix'])
                    assert ic.compare(fd,targets)['unreadable']==['unix']
                    f.unlink()
                    os.mkfifo(f)
                    assert ic.compare(fd,targets)['unreadable']==['unix']
                    f.unlink()
                    extract(p,'unix')
                    folder=root/'platform'
                    folder.rename(root/'original')
                    folder.symlink_to(root/'original')
                    assert ic.compare(fd,targets)['provider_state']=='INCOMPLETE'
                    print(p, '8 providers,', changed, 'cross-profile substitutions refused,',
                          'changed, missing, link, FIFO, linked directory rejected. HOLD')
                finally:
                    os.close(fd)
    for root in (Path('/'),):
        try:
            ic.inspect(root,path,digest)
        except ValueError:
            continue
        raise AssertionError('system root accepted')
    print('Run',meta['run'],'attempt',meta['attempt'],'offline SDK copies only')


if __name__=='__main__':
    test(Path(sys.argv[1]),sys.argv[2])
