#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline review of a TL11 *stock* return rehearsal. No guest operation."""
from pathlib import Path
import argparse
import re
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import review as rv
from review import require

IMAGE='9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82'
ORDER=(('stock-control','cold'),('trial-0','early'),('return-0','cold'),
       ('trial-1','at-loader'),('return-1','cold'),('trial-2','after-kernel'),
       ('return-2','cold'),('repeat-cold','cold'))


def check_phases(report, expected_status):
    for field in ('efi_partition','uefi_path','base_unchanged'):
        require(report.get(field) is True,field)
    for field in ('network','candidate_installed','physical_gpu'):
        require(report.get(field) is False,field)
    require(report.get('image')==IMAGE and report.get('status')==expected_status,
            'pinned image and terminal status')
    rows=report['runs']
    require(len(rows)==len(ORDER),'expected eight boots')
    for row,(tag,mode) in zip(rows,ORDER):
        require((row['id'],row['mode'])==(tag,mode) and row['firmware']=='OVMF',
                'rehearsal order or firmware '+tag)
        require(all(row.get(k) is True for k in ('ok','running','single_overlay')) and
                'prompt_refresh' not in row,'QMP state or isolation '+tag)
        observed=row.get('observations')
        require(type(observed)==list and observed==sorted(set(observed)), 'milestone list '+tag)
        values=set(observed)
        require(values<={'loader','os','kernel','login','console-session'},'unknown or panic '+tag)
        if mode=='early':
            require(not values,'early phase '+tag)
        elif mode=='at-loader':
            require(values=={'loader','os'},'loader phase '+tag)
        elif mode=='after-kernel':
            require({'kernel','os'}<=values<={'loader','os','kernel'},'kernel phase '+tag)
        else:
            require({'os','kernel'}<=values and
                    len(values & {'login','console-session'})==1,'cold boot '+tag)
            if 'console-session' in values:
                frames=row.get('session_frames')
                screen=row.get('screen',{})
                counts=[screen.get(k,0) for k in ('tail1-shell','tail2-shell','pixel-shell')]
                require(type(frames)==int and frames>=2 and
                        all(type(x)==int and x>=0 for x in counts) and
                        sum(counts)>=frames,'two fresh prompts '+tag)


def check(report):
    check_phases(report,'independent-disk rehearsal only')
    return 'OVMF_STOCK_ONLY'


def read_archive(repo,folder,head,run,attempt):
    require(re.fullmatch('[0-9a-f]{40}',head) and run>0 and attempt>0,'trigger identity')
    name=f'TL11-return-{run}-{attempt}'
    items=[x for x in rv.obj((folder/'artifacts.json').read_bytes())['artifacts'] if x['name']==name]
    require(len(items)==1,'ambiguous archive')
    item=items[0]
    job=item['workflow_run']
    require(job['id']==run and job['head_sha']==head and job['head_branch']==rv.BRANCH and
            job['head_repository_id']==job['repository_id']==rv.REPO_ID and
            type(item['id'])==int and item['id']>0 and item['expired'] is False,'artifact source')
    path=folder/(str(item['id'])+'.zip')
    require(path.stat().st_size==item['size_in_bytes'] and
            'sha256:'+rv.file_digest(path)==item['digest'],'size or checksum')
    parent=rv.git(repo,'show','-s','--format=%P',head).decode().strip()
    request=rv.TL+'/recovery/lab/request.txt'
    require(re.fullmatch('[0-9a-f]{40}',parent) and
            rv.git(repo,'diff','--name-only',parent,head).decode().splitlines()==[request] and
            rv.git(repo,'show',head+':'+request)==(parent+'\n').encode(),'request parent')
    with zipfile.ZipFile(path) as archive:
        require(rv.inventory(archive)=={'input.txt','return.json'},'return inventory')
        pin=rv.git(repo,'rev-parse',head,parent,head+'^{tree}')
        require(rv.read(archive,'input.txt')==pin,'Git receipt')
        report=rv.obj(rv.read(archive,'return.json'))
    return {'run':run,'attempt':attempt,'commit':head,'parent':parent,'id':item['id'],
            'digest':item['digest'],'physical_return':'UNVERIFIED',
            'installable':False,'candidate_installed':False,'boots':len(report['runs'])}, report


def verify(repo,folder,head,run,attempt):
    meta,report=read_archive(repo,folder,head,run,attempt)
    return dict(meta,status=check(report))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('repo',type=Path)
    cli.add_argument('folder',type=Path)
    cli.add_argument('head')
    cli.add_argument('run',type=int)
    cli.add_argument('attempt',type=int)
    args=cli.parse_args()
    print(rv.encode(verify(**vars(args))).decode(),end='')
