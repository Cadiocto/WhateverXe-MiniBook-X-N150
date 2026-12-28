#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Audit TL12 stripe accounting. A valid diagnostic report grants no boot readiness."""
import json
import math
from pathlib import Path
import sys

CAUSES={'read','header','geometry-or-size','foreground-majority','blank',
        'height','width','ocr-empty','ocr-failed','ocr-timeout','no-stripe'}
IMAGE='9cb3d5311f37ed4e0876f5b4b1af359bb521f5497c5c4e6ce8bf395681fc2d82'


def require(condition,field):
    if not condition:
        raise ValueError(field)


def number(n,lo,hi):
    return type(n)==int and lo<=n<=hi


def unique(items):
    result=dict(items)
    require(len(items)==len(result),'duplicate key')
    return result


def geometry(frame):
    require(set(frame)=={'width','height','bands'},'unexpected geometry')
    w,h=frame['width'],frame['height']
    require(number(w,1,2048) and number(h,1,1536),'full-screen bounds')
    require(type(frame['bands'])==list and len(frame['bands'])<=5,'foreground bands')
    total=0
    for i,band in enumerate(frame['bands']):
        require(set(band)=={'height','width','gap'},'unexpected band')
        require(number(band['height'],1,h) and number(band['width'],1,w) and
                number(band['gap'],int(i>0),h),'band bounds')
        total+=band['height']+band['gap']
    require(total<=h,'impossible band layout')


def pair_counts(row):
    if 'watch_frames' in row or 'watch_pairs' in row:
        n=row.get('watch_frames')
        watched=row.get('watch_pairs',0)
        attempts=row.get('pre_ocr_pairs',0)
        require(row.get('mode')=='cold' and number(n,0,1000) and
                number(attempts,0,300) and number(watched,0,min(n,attempts)),
                'watch counts')
    fields={'pre_ocr_pairs','raster_pairs','confirmed_pre_ocr_pair','last_pair_ms'}
    if not fields.intersection(row):
        return
    attempts=row.get('pre_ocr_pairs')
    matched=row.get('raster_pairs',0)
    require(row.get('mode')=='cold' and number(attempts,1,300) and
            number(matched,0,attempts),'capture pair count')
    require(number(row.get('last_pair_ms'),450,3000),'capture interval')
    if 'confirmed_pre_ocr_pair' in row:
        require(row['confirmed_pre_ocr_pair'] is True and matched and
                number(row.get('session_frames'),2,2),'missing prompt pair')


def check(row):
    pair_counts(row)
    stats=row.get('screen',{})
    total=stats.get('stripe-unavailable',0)
    counts={k[13:]:v for k,v in stats.items() if k.startswith('stripe-cause-')}
    require(set(counts)<=CAUSES and all(number(n,1,2000) for n in counts.values()),
            'unknown reason or count')
    require(number(total,0,2000) and sum(counts.values())==total,'stripe accounting')
    require(type(row['seconds']) in (int,float) and math.isfinite(row['seconds']) and
            row['seconds']>=0,'duration')
    require(type(row['running'])==bool and row['single_overlay'] is True,'QMP state')
    require((total>0)==('stripe_last_unavailable' in row),'missing or stale last reason')
    if total:
        trace=row['stripe_last_unavailable']
        cause=trace['reason']
        require(cause in counts,'last reason never observed')
        require(set(trace)<={'reason','height','width','background_permille'},'extra trace')
        for field,lo,hi in [('height',1,1536),('width',1,2048),('background_permille',0,1000)]:
            if field in trace:
                require(number(trace[field],lo,hi),'out-of-range trace')
        if cause in ('height','width') or cause.startswith('ocr-'):
            require('background_permille' in trace and 'height' in trace,'incomplete trace')
            require((cause=='height') != (6<=trace['height']<=32),'height condition')
            require(('width' in trace)==(cause!='height'),'width availability')
            if 'width' in trace:
                require((cause=='width') != (80<=trace['width']<=480),'width condition')
    if 'last_geometry' in row:
        geometry(row['last_geometry'])
    return total,counts


def live_session(row):
    # The TL12 sampler queries QMP on both frames. A receipt from old
    # firmware rehearsals cannot establish the first guest status.
    require(row.get('running') is True and row.get('ok') is True,'QMP sample')
    if row['mode']!='cold':
        return
    require('console-session' in row['observations'],'expected automatic console')
    require(number(row.get('session_frames'),2,2),'two consecutive full prompts')
    pair_counts(row)
    require(row.get('confirmed_pre_ocr_pair') is True,'expected paired raster evidence')
    require(number(row.get('live_first_frames'),1,2000),'missing live first sample')
    counts=[row['screen'].get(k,0) for k in ('tail1-shell','tail2-shell','pixel-shell')]
    require(all(number(n,0,2000) for n in counts) and
            sum(counts)>=row['live_first_frames']+1,'first and final prompts')


def audit(doc):
    require(doc['image']==IMAGE and doc['base_unchanged'] is True,'base image')
    require(all(doc[k] is False for k in ('candidate_installed','physical_gpu','network')),
            'control must be offline and stock')
    require(doc['efi_partition'] is True,'EFI partition')
    rows=doc['runs']
    require(rows and rows[0]['id']=='stock-control' and rows[0]['firmware']=='OVMF',
            'missing OVMF control')
    for row in rows:
        total,counts=check(row)
        require(row['firmware'] in ('OVMF','SeaBIOS'),'firmware')
        print(row['firmware'],row['seconds'],'s, QMP running',row['running'],
              'unavailable',total,'accounted',sum(counts.values()),sorted(counts.items()))
    if doc.get('uefi_path') is True and doc.get('status')=='independent-disk rehearsal only':
        for row in rows:
            live_session(row)
        print('Both QMP observations present on cold sessions.')
    print('Accounting only. No readiness decision. Physical return HOLD.')


if __name__=='__main__':
    audit(json.loads(Path(sys.argv[1]).read_bytes(),object_pairs_hook=unique))
