#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare a separate, offline i86pc root tree with a verified Native Review."""
from pathlib import Path
import argparse
import io
import zlib
import struct
import os
import stat
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import review as rv

# Gate c893, usr/src/pkg/manifests/system-kernel{,-platform}.p5m.
# krtld/kobj.c skips the SONAME dtracestubs during primary dependency load.
OUTSIDE={
    'fs/fifofs':'kernel/fs/amd64/fifofs',
    'misc/acpica':'kernel/misc/amd64/acpica',
    'misc/pci_autoconfig':'kernel/misc/amd64/pci_autoconfig',
    'misc/pcie':'platform/i86pc/kernel/misc/amd64/pcie',
}
ROTFB='usr/lib/xorg/modules/drivers/amd64/illumosfb_drv.so'
FALLBACK='db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720'
MAX_BYTES=128*1024*1024


def file_at(root,relative):
    """Fixed paths only. Never follow symlinks or open a device node."""
    rv.safe(relative)
    flags=os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd=os.dup(root)
    try:
        parts=relative.split('/')
        for segment in parts[:-1]:
            child=os.open(segment,flags,dir_fd=fd)
            os.close(fd)
            fd=child
        before=os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)
        rv.require(stat.S_ISREG(before.st_mode) and 0<before.st_size<=MAX_BYTES,'regular file')
        with os.fdopen(os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb') as f:
            data=f.read(MAX_BYTES+1)
            after=os.fstat(f.fileno())
            rv.require(os.path.samestat(before,after) and before.st_mtime_ns==after.st_mtime_ns
                       and before.st_ctime_ns==after.st_ctime_ns and
                       before.st_size==after.st_size==len(data),'unstable file')
            return data
    finally:
        os.close(fd)


# c893 krtld/kobj.c:3150-3159 defers SDT and x86 SMAP relocations.
# Keep these separate from both ordinary dependencies and resolved imports.
DIRECT={'npe':'misc/pcie','rootnex':'misc/acpica'}


def outstanding(archive,profile):
    proof=rv.obj(rv.read(archive,f'profiles/{profile}/static.json'))
    rows=[proof['dependencies'][role]['sdk_imports_without_packaged_provider']
          for role in rv.LABELS]
    rv.require(rows[0]==rows[1],'provider gap drift between A0 and A1')
    return rows[0]


def check_exports(gaps,functions):
    deferred={'sdt':0,'smap':0}
    needed={}
    unknown={}
    for role,imports in gaps.items():
        rv.require(role in rv.PROVIDERS and len(set(imports))==len(imports),'SDK gap source')
        for name in sorted(imports):
            if name.startswith('__dtrace_probe_'):
                deferred['sdt']+=1
            elif name in ('smap_disable','smap_enable'):
                deferred['smap']+=1
            elif role in DIRECT and DIRECT[role] in rv.NEEDED[role]:
                needed.setdefault(DIRECT[role],[]).append(name)
            else:
                unknown.setdefault(role,[]).append(name)
    result={}
    for dep,names in needed.items():
        missing=sorted(set(names)-functions.get(dep,set()))
        state=('NO_ELF' if dep not in functions else
               'MISSING_FUNCTIONS' if missing else 'FUNCTION_NAMES_ONLY')
        result[dep]={'state':state,'required':len(names),'missing':missing}
    return {'deferred_by_krtld':deferred,'external_functions':result,
            'no_direct_owner':unknown,'runtime_abi':'UNVERIFIED'}


def compare(root,targets,load=file_at,*,gaps=None):
    rv.require(set(OUTSIDE)|{'dtracestubs'}==set(rv.EXTERNAL),'external inventory changed')
    rv.require(set(targets)==set(rv.PROFILES),'profile coverage')
    for profile,target in targets.items():
        rv.target_check(profile,target)
    matched=set(rv.PROFILES)
    providers={}
    missing=[]
    outside={}
    functions={}
    for role,relative in rv.PROVIDERS.items():
        try:
            digest=rv.sha(load(root,relative))
            hits=[p for p in rv.PROFILES if targets[p]['providers'][role]['sha256']==digest]
        except (OSError,ValueError):
            missing.append(role)
            hits=[]
        matched.intersection_update(hits)
        providers[role]=hits
    for dep,relative in OUTSIDE.items():
        try:
            data=load(root,relative)
            elf=rv.inspect_elf(data,dep,sdk_child=True)
            functions[dep]=elf['functions']
            outside[dep]={'sha256':rv.sha(data),'needed':elf['deps'],'state':'ELF_ONLY'}
        except (OSError,ValueError,struct.error,zlib.error):
            outside[dep]={'state':'UNVERIFIED'}
    try:
        rotfb='MATCH' if rv.sha(load(root,ROTFB))==FALLBACK else 'DIFFERENT'
    except (OSError,ValueError):
        rotfb='UNVERIFIED'
    status='INCOMPLETE' if missing else 'MIXED_OR_DIFFERENT'
    if len(matched)==1:
        status='EXACT_PROVIDER_SET'
    checks=None
    if len(matched)==1 and gaps is not None:
        checks=check_exports(gaps[next(iter(matched))],functions)
    return {'state':'HOLD','sdk_gap_check':checks,'installable':False,'runtime_abi':'UNVERIFIED',
            'provider_state':status,'exact_profiles':sorted(matched),
            'matches':providers,'unreadable':missing,'rotfb12':rotfb,'external':outside,
            'skipped_by_primary_loader':['dtracestubs']}


def inspect(root,review,digest):
    rv.require(not root.is_symlink() and root.is_dir() and
               not root.samefile('/'),'separate offline tree required')
    meta=rv.verify(review,digest)
    archive=review.read_bytes()
    rv.require(rv.sha(archive)==digest,'changed review')
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        targets={p:rv.obj(rv.read(z,f'profiles/{p}/TARGET.json')) for p in rv.PROFILES}
        gaps={p:outstanding(z,p) for p in rv.PROFILES}
    del archive
    fd=os.open(root,os.O_RDONLY|os.O_NOFOLLOW|os.O_DIRECTORY)
    try:
        first=compare(fd,targets,gaps=gaps)
        rv.require(first==compare(fd,targets,gaps=gaps),'offline tree changed between reads')
    finally:
        os.close(fd)
    return {**first,'run':meta['run'],'attempt':meta['attempt'],'review_sha256':digest}


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('image_root',type=Path)
    cli.add_argument('review',type=Path)
    cli.add_argument('sha256')
    args=cli.parse_args()
    result=inspect(args.image_root,args.review,args.sha256)
    print(rv.encode(result).decode(),end='')
    # No return value of zero could be mistaken for permission to load.
    sys.exit(13 if result['provider_state']=='EXACT_PROVIDER_SET' else 12)
