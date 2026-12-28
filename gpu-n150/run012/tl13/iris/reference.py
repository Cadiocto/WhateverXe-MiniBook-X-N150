#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reproduce the exact CHECK-3 CPU reference and independent replay fixture from run 6."""
from pathlib import Path
import base64
import hashlib
import re
import runpy
import struct
import sys
import zipfile

root = Path(__file__).resolve().parent
r = runpy.run_path(str(root/'replay.py'))
require = r['require']
sha = lambda b: hashlib.sha256(b).hexdigest()


def read(path):
    require(path.stat().st_size == 79403 and
            sha(path.read_bytes()) == '7119fb588c49a128b8130c64b55d2ce5cc7d2eec1c3c09a0a06e81686ae95176',
            'run 6 archive')
    with zipfile.ZipFile(path) as z:
        require(z.read('input').decode().splitlines() ==
                ['ee05dfeb927f9cf39b8603c99c60f3a2f3277784','45e3f97f6b097633a192cb54f04ab94f40ada0aa'],
                'origin')
        log = z.read('iris.log').decode()
    rec, = re.findall(r'^TL13_RECORD (\S+)$',log,re.M)
    raw = base64.b64decode(rec,validate=True)
    require(sha(raw) == r['pairs'][1][1], 'metadata differs from run 5')
    batches=[]
    for off,chunk in re.findall(r'^TL13_BATCH (\d+) (\w+)$',log,re.M):
        if off=='0':
            batches.append(bytearray())
        require(len(batches[-1])==int(off),'batch extent')
        batches[-1].extend(bytes.fromhex(chunk))
    require(len(batches)==2 and all(sha(b)==r['batch'] for b in batches),'batch changed')
    parts={}
    blocks=[(0,0,batches[0])]
    for name,i,off,n,digest,data in re.findall(
            r'^TL13_STATE (\S+) (\d+) (\d+) (\d+) (\w+) (\w+)$',log,re.M):
        payload=bytes.fromhex(data)
        require(len(payload)==int(n) and sha(payload)==digest and name not in parts,'window')
        parts[name]=payload
        blocks.append((int(i),int(off),payload))
    require(list(parts)==['curbe','descriptor','program-window','bindings','surface-0'],'windows')
    assembly=re.findall(r'^Native code for unnamed compute shader .*?^\(W\).*?\{EOT,@1\}$', log,re.M|re.S)
    require(len(assembly)==2 and assembly[0]==assembly[1],'disassembly')
    steps=['112 to 112 bytes', '2044:d', 'untyped_read:x simd8 (8) bti(0)',
           '0x9e3779b9', 'untyped_write:x simd8 (8) bti(0)', '{EOT,@1}']
    pos=0
    for step in steps:
        pos=assembly[0].index(step,pos)+len(step)
    prog=parts['program-window'][:112]
    require(struct.unpack_from('<I',prog,12)[0]==2044 and
            struct.unpack_from('<I',prog,76)[0]==0x9e3779b9,'immediates')
    return raw,blocks,assembly[0]


def generate(blocks):
    lines=['/* SPDX-License-Identifier: MIT',
           ' * Non-executable comparison data. Recreate with tl13/iris/reference.py.',
           ' * Mesa b69adc2a, CHECK-3, CPU shim run 52354138282 only. */']
    for label,(_,_,blob) in zip(('batch','curbe','desc','eu','table','surface'),blocks):
        if label=='eu':
            blob=blob[:112]
        lines.append('static const u32 c3_ref_'+label+'[] = {')
        words=struct.unpack('<%dI'%(len(blob)//4),blob)
        for j in range(0,len(words),4):
            lines.append('\t'+', '.join('0x%08x'%w for w in words[j:j+4])+',')
        lines.append('};')
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    path,out=map(Path,sys.argv[1:])
    raw,blocks,asm=read(path)
    (out/'i915n_iris_ref.inc').write_text(generate(blocks))
    (out/'shader.txt').write_text(asm+'\n')
    (out/'windows').write_bytes(b''.join(struct.pack('<III',i,off,len(b))+b for i,off,b in blocks[1:]))
    print('CPU #6 matches #5. SIMD8 BTI0, offset 2044, XOR, EOT. EU 112 SHA-256',sha(blocks[3][2][:112]))
