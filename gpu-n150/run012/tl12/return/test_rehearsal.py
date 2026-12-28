#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline mutation checks for an authenticated return.json. No VM or device access."""
from copy import deepcopy
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'tl11/package'))
sys.path.insert(0,str(here))
import return_review as rr
import check_control as cc


def verify(doc):
    cc.require(rr.check(doc)=='OVMF_STOCK_ONLY','eight OVMF boots')
    for row in doc['runs']:
        cc.check(row)
        cc.live_session(row)


def reject(doc,where):
    try:
        verify(doc)
    except ValueError:
        return
    raise ValueError('accepted changed field '+where)


def test(path):
    report=rr.rv.obj(path.read_bytes())
    verify(report)
    n=0
    for i,row in enumerate(report['runs']):
        cases=[('ok',False),('running',False),('single_overlay',False),('firmware','SeaBIOS'),
               ('id','unknown'),('observations',sorted(row['observations']+['panic']))]
        if row['mode']=='cold':
            cases.extend([('session_frames',1),('confirmed_pre_ocr_pair',False),('raster_pairs',0),
                          ('last_pair_ms',449),('last_pair_ms',3001),('live_first_frames',0),
                          ('watch_frames',-1),('watch_pairs',1000)])
        for field,val in cases:
            doc=deepcopy(report)
            doc['runs'][i][field]=val
            reject(doc,row['id']+' '+field)
            n+=1
    for field in ('base_unchanged','network','physical_gpu','candidate_installed',
                  'uefi_path','efi_partition'):
        doc=deepcopy(report)
        doc[field]=not doc[field]
        reject(doc,field)
        n+=1
    print('Full OVMF receipt validated with both reviewers. Rejected',n,'of',n,'changed reports.')


if __name__=='__main__':
    test(Path(sys.argv[1]))
