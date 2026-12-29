# SPDX-License-Identifier: MIT
"""Compare a separate, read-only offline tree with one explicit native profile.
This is an inventory of files, never a guest boot or an installation decision.
"""
from pathlib import Path
import argparse
import io
import os
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tl11/package'))
import image_check as ic
from image_check import rv

MODES=('headless','display')
COMMON=('drm_core','linuxkpi','drm_helpers','drm_kms')
PATHS={name:'kernel/misc/amd64/'+name for name in COMMON}
PATHS.update({mode:'kernel/drv/amd64/i915n' for mode in MODES})


def inputs(review,digest):
    meta=rv.verify(review,digest)
    content=review.read_bytes()
    rv.require(rv.sha(content)==digest,'changed review')
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        targets={p:rv.obj(rv.read(z,f'profiles/{p}/TARGET.json')) for p in rv.PROFILES}
        gaps={p:ic.outstanding(z,p) for p in rv.PROFILES}
    return meta,targets,gaps


def measure(fd,targets,gaps,profile,label,mode):
    rv.require(profile in rv.PROFILES and label in rv.LABELS and mode in MODES,
               'explicit profile, variant and mode required')
    rv.require(set(PATHS)==set(rv.MODULES),'module roles changed')
    sdk=ic.compare(fd,targets,gaps=gaps)
    exact=sdk['exact_profiles']==[profile]
    expected=targets[profile]['modules'][label]
    hashes={}
    for role in (*COMMON,mode):
        try:
            hashes[role]=rv.sha(ic.file_at(fd,PATHS[role]))
        except (OSError,ValueError):
            hashes[role]=None
    missing=sorted(role for role,value in hashes.items() if not value)
    different=sorted(role for role,value in hashes.items() if value and value!=expected[role])
    return dict(sdk=sdk,profile=profile,variant=label,mode=mode,modules=hashes,
                missing=missing,different=different,
                selected_elf_set='MATCH' if exact and not missing and not different else 'INCOMPLETE_OR_MIXED',
                boot_archive='UNVERIFIED',guest_root='UNVERIFIED',vm_driver='NOT_TESTED',
                physical_return='UNVERIFIED',state='HOLD',installable=False)


def inspect(root,review,digest,profile,label,mode):
    rv.require(not root.is_symlink() and root.is_dir() and not root.samefile('/'),
               'separate offline directory required')
    meta,targets,gaps=inputs(review,digest)
    fd=os.open(root,os.O_RDONLY|os.O_NOFOLLOW|os.O_DIRECTORY)
    try:
        args=fd,targets,gaps,profile,label,mode
        first=measure(*args)
        rv.require(first==measure(*args),'tree changed during inspection')
        rv.require(os.path.samestat(os.fstat(fd),root.lstat()),'root changed')
    finally:
        os.close(fd)
    return dict(first,run=meta['run'],attempt=meta['attempt'],commit=meta['source']['commit'],
                source_trees=meta['source']['source_trees'],review_sha256=digest)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('review',type=Path)
    cli.add_argument('digest')
    cli.add_argument('profile',choices=rv.PROFILES)
    cli.add_argument('label',choices=rv.LABELS)
    cli.add_argument('mode',choices=MODES)
    result=inspect(**vars(cli.parse_args()))
    print(rv.encode(result).decode(),end='')
    sys.exit(13 if result['selected_elf_set']=='MATCH' else 12)
