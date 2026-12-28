#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Disassemble verified i915_driver.o inputs and final modules. A direct call is not a GPU run."""
import argparse
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
import tempfile
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import review as rv
from review import require

RESERVE = 'i915n_check3_reserve'
OWNER = 'lkpi_npe_probe_owner'
CALLERS = {'i915_driver_probe', 'i915_driver_probe_reserved',
           'i915_driver_register', 'i915n_private_register'}


def analyze(data, *, external=(OWNER,), internal=(RESERVE,)):
    """Match amd64 E8 rel32 instructions, relocation targets and enclosing functions."""
    require(len(data)>=64 and data[:7]==b'\x7fELF\x02\x01\x01' and
            struct.unpack_from('<HHI',data,16)==(1,62,1),'amd64 ET_REL required')
    off=struct.unpack_from('<Q',data,40)[0]
    width,n,si=struct.unpack_from('<HHH',data,58)
    require(width==64 and 0<si<n and off+width*n<=len(data),'section table')
    sh=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*64) for i in range(n)]

    def section(i):
        require(0<i<n and sh[i][4]+sh[i][5]<=len(data),'section range')
        return data[sh[i][4]:sh[i][4]+sh[i][5]]

    def name(strings,start):
        end=strings.find(b'\0',start)
        require(0<=start<=end,'symbol string')
        return strings[start:end].decode('ascii')

    names=section(si)
    def unique(key):
        hits=[i for i,h in enumerate(sh) if name(names,h[0])==key]
        require(len(hits)==1,'missing or duplicate '+key)
        return hits[0]

    text=unique('.text')
    tab=unique('.symtab')
    require(sh[text][1]==1 and sh[text][2]&4 and sh[tab][1]==2 and
            sh[tab][9]==24 and 0<sh[tab][6]<n and sh[sh[tab][6]][1]==3,
            'executable text and static symbols')
    strings=section(sh[tab][6])
    code=section(text)
    symbols=[(name(strings,pos),info,idx,start,size)
             for pos,info,_,idx,start,size in struct.iter_unpack('<IBBHQQ',section(tab))]
    funcs=[(fn,start,start+size) for fn,info,idx,start,size in symbols
           if idx==text and info&15==2 and size]
    require(all(end<=len(code) for _,_,end in funcs),'function bounds')
    # Decode from instruction boundaries, not a byte search for E8 in an immediate.
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'driver.o'
        path.write_bytes(data)
        dump=sp.check_output(['objdump','-drw','-j','.text',path],text=True,
                             env={**os.environ,'LC_ALL':'C'},timeout=45)
    decoded={int(m[1],16) for m in re.finditer(
        r'^\s*([0-9a-f]+):\s+e8(?: [0-9a-f]{2}){4}\s+callq?\s',dump,re.M)}
    calls=[]
    seen=set()
    for i,h in enumerate(sh):
        if h[7]!=text or h[1] not in (4,9):
            continue
        require(h[1]==4 and h[6]==tab and h[9]==24,'text RELA header')
        for shift,info,addend in struct.iter_unpack('<QQq',section(i)):
            idx=info>>32
            require(idx<len(symbols),'text symbol index')
            fn,kind,ndx,_,_=symbols[idx]
            if fn not in external and fn not in internal:
                continue
            require(shift not in seen,'duplicate relocation')
            seen.add(shift)
            if info&0xffffffff not in (2,4) or addend!=-4 or shift-1 not in decoded:
                continue
            require(0<shift<=len(code)-4 and code[shift-1]==0xe8,'direct branch')
            require((fn in internal and kind==0x12 and ndx==text) or
                    (fn in external and kind in (0x10,0x12) and not ndx),'callee role')
            parents=[sym for sym,lo,hi in funcs if lo<=shift-1 and shift+4<=hi]
            require(len(parents)==1,'ambiguous caller')
            calls.append({'caller':parents[0],'target':fn,'offset':hex(shift-1)})
    return {'object_sha256':rv.sha(data),'calls':calls,
            'reserve_definitions':sum(fn==RESERVE and kind==0x12 and idx==text and size>0
                    for fn,kind,idx,_,size in symbols)}


def verify_role(result,paired,headless,controller):
    require(result['reserve_definitions']==int(paired),'reserve definition count')
    reserve=[c['caller'] for c in result['calls'] if c['target']==RESERVE]
    owner=[c for c in result['calls'] if c['target']==OWNER]
    if paired and headless and controller:
        require(len(reserve)==1 and reserve[0] in CALLERS,'missing or foreign reserve call')
        require(owner,'missing LinuxKPI offer query')
    else:
        require(not reserve and not owner,'unexpected controller call')


def linked_calls(obj,module,paired,headless,controller):
    before=analyze(obj)
    after=analyze(module)
    for result in (before,after):
        verify_role(result,paired,headless,controller)
    # ld -r moves the whole input .text as a unit. The caller, callee and
    # distance between any two retained call sites must be unchanged.
    def relative(result):
        rows=sorted((int(c['offset'],16),c['caller'],c['target']) for c in result['calls'])
        return [(address-rows[0][0],caller,target) for address,caller,target in rows]
    require(relative(before)==relative(after),'different controller calls after link')
    return {**before,'module_sha256':after['object_sha256'],'module_calls':after['calls']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--archives',type=Path,required=True)
    parser.add_argument('--review',type=Path,required=True)
    parser.add_argument('--sha256',required=True)
    args=parser.parse_args()
    meta=rv.verify(args.review,args.sha256)
    src=meta['source']
    expected,_=rv.source(args.repo,src['commit'],src['review_commit'])
    require(src==expected,'review source')
    index=rv.obj((args.archives/'artifacts.json').read_bytes())
    records=rv.lookup(index,args.archives,src,meta['run'],meta['attempt'])
    require(records==meta['artifacts'],'different review inputs')
    controller=OWNER in src['lkpi_exports']
    require(controller==('lkpi_npe_probe_check3' in src['lkpi_exports']),'partial controller')
    results={}
    for profile in rv.PROFILES:
        def path(role):
            return args.archives/(str(records[profile+'/'+role]['id'])+'.zip')
        with zipfile.ZipFile(path('evidence')) as evidence, zipfile.ZipFile(path('native')) as native:
            rv.verify_pair(evidence,native)
            for label in rv.LABELS:
                for kind in ('headless','display'):
                    prefix=f'{label}/i915n/{kind}64/'
                    result=linked_calls(rv.read(native,prefix+'obj/i915_driver.o'),
                                        rv.read(native,prefix+'i915n'),profile=='paired',
                                        kind=='headless',controller)
                    results[profile+'/'+label+'/'+kind]=result
    print(rv.encode({'run':meta['run'],'attempt':meta['attempt'],'commit':src['commit'],
                     'review_sha256':args.sha256,'controller_abi':controller,'objects':results,
                     'scope':'Direct calls in .text of input objects and linked i915n',
                     'runtime':'NOT TESTED','state':'HOLD'}).decode(),end='')


if __name__=='__main__':
    main()
