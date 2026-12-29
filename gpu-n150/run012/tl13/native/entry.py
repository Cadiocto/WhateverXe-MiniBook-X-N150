#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Trace console tables and direct callers in verified native artifacts."""
from pathlib import Path
import re
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from adln import qualify, rv, require, tool, unique

SERVICE = 'vgatext_npe_service'
SESSION = 'vgatext_npe_session'
TABLES = {
    'cb_vgatext_ops':(136, ['vgatext_open','vgatext_close']+['nodev']*5+
            ['vgatext_ioctl','vgatext_devmap','nodev','ddi_devmap_segmap','nochpoll','ddi_prop_op']),
    'vgatext_ops':(88, [None,'vgatext_info','nulldev','nulldev','vgatext_attach',
            'vgatext_detach','nodev','cb_vgatext_ops',None,None,'ddi_quiesce_not_needed'])
}


def tables(symbols, relocs):
    # The Solaris link names local functions by .text plus an addend.
    named = {}
    for line in symbols.splitlines():
        fields=line.split()
        if len(fields)!=4 or fields[2] not in ('t','T','d','D'):
            continue
        addr,size,kind,name=fields
        key=('.text' if kind.lower()=='t' else '.data',int(addr,16))
        named.setdefault(key,[]).append((name,int(size,16)))
    starts={}
    for table,(length,_) in TABLES.items():
        starts[table]=unique((k[1] for k,names in named.items()
                    if k[0]=='.data' and (table,length) in names),table)
    slots={name:{} for name in starts}
    section=None
    for line in relocs.splitlines():
        if line.startswith("Relocation section "):
            section=line.split("'")[1]
            continue
        if section!='.rela.data' or not re.match(r'^\s*[0-9a-f]{16}\s',line):
            continue
        fields=line.split()
        offset=int(fields[0],16)
        for table,start in starts.items():
            pos=offset-start
            if not 0<=pos<TABLES[table][0]:
                continue
            require(pos%8==0 and pos not in slots[table] and len(fields)==7 and
                    fields[2]=='R_X86_64_64' and fields[5]=='+','unexpected callback pointer')
            target,addend=fields[4],int(fields[6],16)
            if target in ('.text','.data'):
                target,_=unique(named.get((target,addend),[]),'table pointer')
            else:
                require(addend==0,'table pointer addend')
            slots[table][pos]=target
    for table,(_,expected) in TABLES.items():
        require(slots[table]=={i*8:name for i,name in enumerate(expected) if name},'changed '+table)
    return {t:{hex(k):name for k,name in sorted(row.items())} for t,row in slots.items()}


def console(path, data, paired, session):
    path.write_bytes(data)
    symbols=tool('nm','-Sa',path)
    relocs=tool('readelf','-rW',path)
    callbacks=tables(symbols,relocs)
    info=qualify.calls.analyze(data,external=('getf','releasef'),internal=(SERVICE,SESSION))
    calls=info['calls']
    expected=([SERVICE]*3+['getf','releasef']) if session else []
    require(sorted(c['target'] for c in calls)==sorted(expected) and
            all(c['caller']==SESSION for c in calls),'session call inventory')
    named=set()
    for line in relocs.splitlines():
        fields=line.split()
        if len(fields)>=5 and fields[4] in (SERVICE,SESSION):
            named.add((int(fields[0],16),fields[4]))
    require(named=={(int(c['offset'],16)+1,c['target']) for c in calls if
            c['target'] in (SERVICE,SESSION)},'unaccounted console reference')
    addresses={}
    for target,expected in ((SERVICE,paired),(SESSION,session)):
        rows=[s.split() for s in symbols.splitlines() if s.endswith(' '+target)]
        require(len(rows)==int(expected),'wrong definition count')
        if rows:
            addr,size,kind,_=rows[0]
            require(kind=='T' and int(size,16)>0,'console definition')
            addr=int(addr,16)
            addresses[target]=hex(addr)
            for match in re.finditer(r'R_X86_64_(?:64|32S?)\s+0+\s+\.text \+ ([a-f0-9]+)', relocs):
                require(int(match[1],16)!=addr,'unexpected console entry pointer')
    return dict(calls=calls,addresses=addresses,tables=callbacks,sha256=rv.sha(data))


def inspect(review,digest):
    meta=rv.verify(review,digest)
    src=meta['source']
    require(rv.source(HERE.parents[3],src['commit'],src['review_commit'])[0]==src,
            'review source identity')
    result={}
    with zipfile.ZipFile(review) as z, tempfile.TemporaryDirectory() as work:
        path=Path(work)/'module'
        for profile in rv.PROFILES:
            prefix=f'profiles/{profile}/'
            names=[n for n in z.namelist() if n.startswith(prefix) and n.endswith('.elf')]
            require(len(names)==20,'ELF set')
            paired=profile=='paired'
            for name in names:
                data=rv.read(z,name)
                if name==prefix+'providers/vgatext.elf':
                    result[profile]=console(path,data,paired,paired and src.get('session_v1',False))
                    continue
                path.write_bytes(data)
                require(not any(s.split()[7:8] in ([SERVICE],[SESSION])
                    for s in tool('readelf','-Ws',path).splitlines()),'external reference to console')
    require(set(result)==set(rv.PROFILES),'missing profile')
    return dict(run=meta['run'],attempt=meta['attempt'],commit=src['commit'],
                profiles=result,review_sha256=digest,elf_count=40,state='HOLD',
                scope='Named symbols across the review, vgatext local ops tables and direct calls only. '
                      'Dynamic consumers and runtime ownership unverified.')


if __name__=='__main__':
    print(rv.encode(inspect(Path(sys.argv[1]),sys.argv[2])).decode(),end='')
