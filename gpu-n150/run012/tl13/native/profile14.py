#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Use the #13 instruction checks on the unchanged Gen12 prefix of #14."""
from pathlib import Path
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'tl11/ci')]
import adln
import entry
import external_sdk as ext
from adln import rv, require

RUN=52557039473
HEAD='4d4514bf2bc1f37e8be359e635324313af4f2a8c'


def check(directory,image=None,digest=None):
    repo=HERE.parents[3]
    src,_=rv.source(repo,HEAD,HEAD)
    old,_=rv.source(repo,adln.HEAD,adln.HEAD)
    require(src['session_v1'] and not old.get('session_v1') and
            old['source_trees']==src['source_trees'],'changed source trees')
    profiles=rv.PROFILES if image else ('paired',)
    index=rv.obj((directory/'artifacts.json').read_bytes())
    records=rv.lookup(index,directory,src,RUN,1,profiles)
    if image:
        meta=rv.verify(Path(image),digest)
        require(meta['source']==src and meta['artifacts']==records and meta['run']==RUN
                and meta['attempt']==1,'different review')
    results={}
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/'sample.elf'
        for profile in profiles:
            def archive(role):
                return directory/(str(records[profile+'/'+role]['id'])+'.zip')
            files=rv.profile_files(src,RUN,1,records,directory,profile)
            if image:
                with zipfile.ZipFile(image) as z:
                    require(all(rv.read(z,n)==b for n,b in files.items()),'different review bytes')
            with zipfile.ZipFile(archive('native')) as native:
                row=adln.inspect(path,profile,files,native)
            paired=profile=='paired'
            row['entry']=entry.console(path,files['profiles/'+profile+'/providers/vgatext.elf'],
                                       paired,paired)
            row['external_sdk']=ext.offline(profile,archive('evidence'),archive('native'))
            results[profile]=row
    return dict(commit=HEAD,run=RUN,attempt=1,artifacts=records,profiles=results,
                paired_only=not image,review_sha256=digest,hardware='NOT_TESTED',state='HOLD')


if __name__=='__main__':
    require(len(sys.argv) in (2,4),'archives [review digest]')
    print(rv.encode(check(Path(sys.argv[1]),*sys.argv[2:])).decode(),end='')
