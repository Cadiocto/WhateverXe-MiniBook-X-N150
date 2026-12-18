"""On an isolated runner, hash a hypothetical UTS_VERSION in a private bytes copy."""
import json
from pathlib import Path
import struct
import sys

from chuwi_abi import inspect, require, sha, string, PROVIDERS

OLD=b'illumos-b566148705'
NEW=b'illumos-c893fd03ad'
CONTROL=b'illumos-c893fd03ae'
N=257


def predict(payload, offset, replacement):
    # The full sysname, nodename, release, version, machine must fit in #11.
    require(0<=offset<=len(payload)-5*N and len(replacement)==len(OLD))
    require(payload[offset:offset+N]==b'SunOS'.ljust(N,b'\0'))
    require(payload[offset+2*N:offset+3*N]==b'5.11'.ljust(N,b'\0'))
    begin=offset+3*N
    require(payload[begin:begin+N]==OLD.ljust(N,b'\0'))
    return payload[:begin]+replacement+payload[begin+len(OLD):]


def probe(raw):
    obs=inspect(raw)
    require(obs['type']==2)
    table,=struct.unpack_from('<Q',raw,40)
    step,count,idx=struct.unpack_from('<HHH',raw,58)
    rows=[struct.unpack_from('<IIQQQQIIQQ',raw,table+i*step) for i in range(count)]

    def section(i):
        start,length=rows[i][4:6]
        require(start<=len(raw)-length)
        return raw[start:start+length]

    names=section(idx)
    ds=[i for i,r in enumerate(rows) if string(names,r[0])=='.data']
    require(ds==[1,11])
    positions=set()
    for i,r in enumerate(rows):
        if r[1] not in (2,11):
            continue
        strings=section(r[6])
        for n,info,vis,si,value,size in struct.iter_unpack('<IBBHQQ',section(i)):
            if string(strings,n)=='utsname':
                require(info==17 and si==ds[-1] and size==N*5)
                positions.add(value-rows[si][3])
    require(len(positions)==1)
    original=section(ds[-1])
    require(sha(original)==obs['sections']['.data'])
    position=positions.pop()
    def change(replacement):
        modified=predict(original,position,replacement)
        require(len(modified)==len(original))
        return sha(modified)
    return dict(vm_file=sha(raw), data=[dict(index=i,bytes=len(section(i)),digest=sha(section(i))) for i in ds],
                target=change(NEW), control=change(CONTROL), rule='UTS_VERSION only, same length',
                observed='VM file only, no target input')


if __name__=='__main__':
    root=Path(sys.argv[1])
    p=Path('/')/PROVIDERS[0]
    with p.open('rb') as f:
        evidence=probe(f.read())
    (root/'version-proof.json').write_text(json.dumps(evidence,sort_keys=True,indent=2)+'\n')
    print('VM utsname, duplicate .data and equal length control recorded')
