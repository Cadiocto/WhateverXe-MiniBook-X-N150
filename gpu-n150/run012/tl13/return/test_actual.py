# SPDX-License-Identifier: MIT
"""Independent offline mutation audit. Use on a verified persistent receipt only."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import persistent as p


def check(r):
    meta=r['receipt']
    report=r['report']
    p.require(meta['status']==p.verify(report) and meta['status'] in (p.STATUS,p.CHAIN_STATUS) and
              meta['physical_return']=='UNVERIFIED' and meta['installable'] is False
              and meta['candidate_installed'] is False and meta['boots']==8,'scope')
    for key in ('run','attempt','id'):
        p.require(type(meta[key]) is int and meta[key]>0,'artifact identity')
    p.require(re.fullmatch(r'sha256:[a-f0-9]{64}',meta['digest']) and
              all(re.fullmatch('[a-f0-9]{40}',meta[k]) for k in ('commit','parent'))
              and meta['commit']!=meta['parent'],'source')
    for row in report['runs']:
        if row['mode']=='cold':
            p.require(p.old.number(row['banner_probes'],1,300) and
                      p.old.number(row['banner_repeats'],0,300) and
                      row['banner_probes']+row['banner_repeats']<=300,'fresh probes')
            p.require(row['stock_before']==row['stock_after'],'stock was written')
            p.require('panic' not in row['observations'] and
                      'console-session' in row['observations'],'console evidence')
        else:
            p.require('banner_probes' not in row and 'banner_repeats' not in row,
                      'unexpected trial probe')


def mutate(data):
    check(data)
    for i,row in enumerate(data['report']['runs']):
        edits=dict(ok=False, running=False, single_overlay=False, firmware='SeaBIOS',
                   id='wrong-stage', inactive_frames=1, seconds=0, observations=sorted(row['observations']+['panic']),
                   shared_flash=False, excluded=False, boot_next_absent=False,
                   disk='trial' if row['disk']=='stock' else 'stock',
                   boot_route='a'*64, stock_before='b'*64, stock_after='c'*64,
                   flash_before='d'*64, flash_after='e'*64)
        if i==0:
            edits['flash_before']=row['flash_after']
            edits['protected_cold']=False
        if i==7:
            edits['protected_cold']=False
            edits['flash_after']='invalid'
        if row['mode']=='cold':
            edits.update(session_frames=1,confirmed_pre_ocr_pair=False,raster_pairs=0,
                         last_pair_ms=449,live_first_frames=0,watch_frames=-1,
                         watch_pairs=999,banner_probes=0,banner_repeats=999,
                         exact_release=row['banner_probes']+1,
                         pre_ocr_pairs=300)
        else:
            edits.update(session_frames=1,live_first_frames=1,exact_release=1)
        for key,bad in edits.items():
            trial=deepcopy(data)
            trial['report']['runs'][i][key]=bad
            yield row['id']+' '+key,trial
    for key in ('base_unchanged','trial_base_unchanged','network','physical_gpu',
                'candidate_installed','uefi_path','efi_partition'):
        trial=deepcopy(data)
        trial['report'][key]=not trial['report'][key]
        yield key,trial


def audit(data):
    n=0
    for label,trial in mutate(data):
        try:
            check(trial)
        except ValueError:
            n+=1
        else:
            raise ValueError('accepted changed field '+label)
    print('Rejected',n,'of',n,'modified persistent reports. OVMF stock only.')


if __name__=='__main__':
    audit(json.loads(Path(sys.argv[1]).read_bytes(),object_pairs_hook=p.old.unique))
