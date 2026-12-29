# SPDX-License-Identifier: MIT
"""Use native review bytes in a temporary directory. Never run any ELF."""
from pathlib import Path
import os
import sys
import tempfile
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import profile_root as p
from profile_root import ic,rv


def run(review,digest):
    meta,targets,gaps=p.inputs(review,digest)
    print('Native',meta['run'],meta['attempt'],meta['source']['commit'],digest)
    with zipfile.ZipFile(review) as z, tempfile.TemporaryDirectory() as work:
        root=Path(work)
        def put(relative,member):
            dest=root/relative
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(rv.read(z,member))
        for profile in rv.PROFILES:
            other='paired' if profile=='stock' else 'stock'
            prefix=f'profiles/{profile}'
            for role,path in rv.PROVIDERS.items():
                put(path,f'{prefix}/providers/{role}.elf')
            fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
            try:
                for label in rv.LABELS:
                    for mode in p.MODES:
                        for role in (*p.COMMON,mode):
                            put(p.PATHS[role],f'{prefix}/{label}/{role}.elf')
                        def check(pr=profile,v=label,m=mode):
                            return p.measure(fd,targets,gaps,pr,v,m)
                        initial=check()
                        assert initial['selected_elf_set']=='MATCH' and not initial['installable']
                        assert initial['sdk']['rotfb12']=='UNVERIFIED'
                        assert all(v['state']=='UNVERIFIED' for v in initial['sdk']['external'].values())
                        assert check(other)['selected_elf_set']!='MATCH'
                        assert check(m='headless' if mode=='display' else 'display')['selected_elf_set']!='MATCH'
                        assert check(v='A1' if label=='A0' else 'A0')['selected_elf_set']!='MATCH'
                        for role in (*p.COMMON,mode):
                            file=root/p.PATHS[role]
                            payload=file.read_bytes()
                            file.unlink()
                            missing=check()
                            assert missing['sdk']['provider_state']=='EXACT_PROVIDER_SET'
                            assert missing['selected_elf_set']!='MATCH' and missing['missing']==[role]
                            file.write_bytes(payload[:-1]+bytes([payload[-1]^1]))
                            changed=check()
                            assert changed['selected_elf_set']!='MATCH' and changed['different']==[role]
                            file.write_bytes(payload)
                        assert check()==initial
                        print(profile,label,mode,'8+5 exact; 3 wrong selections, 5 missing and 5 changed rejected')
            finally:
                os.close(fd)
        final=p.inspect(root,review,digest,profile,label,mode)
        assert final['selected_elf_set']=='MATCH' and final['state']=='HOLD'
        print('Four external providers and ROTFB missing in all 8 fixtures. No boot archive or guest test. HOLD.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit(2)
    run(Path(sys.argv[1]),sys.argv[2])
