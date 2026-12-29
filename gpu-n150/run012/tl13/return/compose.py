#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Rehearse file selection offline, including external SDK evidence and ROTFB."""
from pathlib import Path
import argparse
import os
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'rotfb'),str(HERE.parents[1]/'tl11/ci')]
import profile_root as p
from profile_root import ic, rv
from review import require
import external_sdk as ext
import module12


def rehearse(archives,review,digest,rotfb):
    meta,targets,gaps=p.inputs(review,digest)
    src=meta['source']
    require(rv.source(HERE.parents[3],src['commit'],src['review_commit'])[0]==src,
            'review source identity')
    records=rv.lookup(rv.obj((archives/'artifacts.json').read_bytes()),archives,
                      src,meta['run'],meta['attempt'])
    require(records==meta['artifacts'],'different original inputs')
    stock=rotfb.read_bytes()
    ddx=module12.decode(stock)
    require(ddx['sha256']==ic.FALLBACK,'different stock module')
    # Never infer the older SDK from a newer one. #13 has no companion
    # manifest. The new session and companion files arrived together.
    with_extras=src.get('session_v1',False)
    results={}
    dependencies={}
    with zipfile.ZipFile(review) as z:
        for profile in rv.PROFILES:
            def archive(role):
                return archives/(str(records[profile+'/'+role]['id'])+'.zip')
            prefix='profiles/'+profile+'/'
            original=rv.profile_files(src,meta['run'],meta['attempt'],records,archives,profile)
            require(all(rv.read(z,n)==b for n,b in original.items()),'different review bytes')
            extras={}
            if with_extras:
                deps=ext.offline(profile,archive('evidence'),archive('native'))
                dependencies[profile]=deps
                with zipfile.ZipFile(archive('evidence')) as evidence:
                    for role,path in ext.PATHS.items():
                        data=rv.read(evidence,ext.PREFIX+Path(path).name)
                        require(rv.sha(data)==deps['manifest']['external'][role]['sha256'],'extra bytes')
                        extras[path]=data
            with tempfile.TemporaryDirectory() as work:
                root=Path(work)
                def put(name,data):
                    path=root/name
                    path.parent.mkdir(parents=True,exist_ok=True)
                    path.write_bytes(data)
                for role,path in rv.PROVIDERS.items():
                    put(path,original[prefix+'providers/'+role+'.elf'])
                for path,data in extras.items():
                    put(path,data)
                put(ic.ROTFB,stock)
                fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
                try:
                    for label in rv.LABELS:
                        for mode in p.MODES:
                            key='/'.join((profile,label,mode))
                            for role in (*p.COMMON,mode):
                                put(p.PATHS[role],original[prefix+label+'/'+role+'.elf'])
                            def check():
                                result=p.measure(fd,targets,gaps,profile,label,mode)
                                sdk=result['sdk']
                                require(result['selected_elf_set']=='MATCH' and not result['installable']
                                        and sdk['rotfb12']=='MATCH','profile or ROTFB mismatch')
                                for rel,expected in extras.items():
                                    require(ic.file_at(fd,rel)==expected,'wrong external file')
                                if with_extras:
                                    for name,path in ic.OUTSIDE.items():
                                        require(sdk['external'][name]['sha256']==rv.sha(extras[path]),
                                                'wrong external provider')
                                    links=sdk['sdk_gap_check']
                                    require(not links['no_direct_owner'] and
                                            all(r['state']=='FUNCTION_NAMES_ONLY' for r in
                                                links['external_functions'].values()),'static link gap')
                                else:
                                    require(all(r['state']=='UNVERIFIED' for r in sdk['external'].values()),
                                            'require negative control')
                                return dict(kernel_elf=13+len(extras),rotfb12=sdk['rotfb12'],
                                            companion_files=len(extras),state='HOLD')
                            row=check()
                            rejected=0
                            for name,data in {**extras,ic.ROTFB:stock}.items():
                                try:
                                    put(name,data[:-1]+bytes([data[-1]^1]))
                                    try:
                                        check()
                                    except ValueError:
                                        rejected+=1
                                    else:
                                        raise ValueError('accepted changed file '+name)
                                finally:
                                    put(name,data)
                            require(check()==row and rejected==len(extras)+1,'restore inputs')
                            results[key]=dict(row,changed_rejected=rejected)
                finally:
                    os.close(fd)
    return dict(run=meta['run'],attempt=meta['attempt'],commit=src['commit'],
                review_sha256=digest,rotfb=ddx,selections=results,companions=dependencies,
                state='HOLD',installable=False,guest_root='UNVERIFIED',runtime_abi='UNVERIFIED',
                scope='Temporary file selections. No boot archive, load, installation or activation.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archives',type=Path)
    cli.add_argument('review',type=Path)
    cli.add_argument('digest')
    cli.add_argument('rotfb',type=Path)
    print(rv.encode(rehearse(**vars(cli.parse_args()))).decode(),end='')
