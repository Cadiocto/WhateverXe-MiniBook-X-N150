"""Strict decoder for one independently hashed VM section. v1 is never edited."""
from pathlib import Path
import json
import struct
import subprocess as sp
import sys
import zlib
import chuwi_abi as c

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
import compare_ctf

PIN='c6b7fd372ed6b1627472a7ee8a018b0d5e40486871757364d931149a325f61b8'


def padded(section, approved, tail_size, external=b""):
    c.require(c.sha(section)==approved and 0 < tail_size <= c.LIMIT)
    magic,version,flags,*fields=struct.unpack_from('<HBB8I',section)
    length=fields[-1]+fields[-2]
    c.require((magic,version,flags)==(0xcff1,2,1) and length<=c.LIMIT)
    raw=zlib.decompressobj()
    body=raw.decompress(section[36:],length+1)
    c.require(raw.eof and len(body)==length and not raw.unconsumed_tail)
    c.require(len(raw.unused_data)==tail_size and not any(raw.unused_data))
    # No rstrip: the checksum at the end of the compressed stream can include zeros.
    return c.layout(section[:-tail_size],external)


def probe(out):
    file,parent=[Path('/')/p for p in c.PROVIDERS[:2]]
    b=file.read_bytes()
    c.require(c.inspect(b)['sections']['.SUNW_ctf']==PIN)
    table,=struct.unpack_from('<Q',b,40)
    step,count,idx=struct.unpack_from('<HHH',b,58)
    rows=[struct.unpack_from('<IIQQQQIIQQ',b,table+i*step) for i in range(count)]
    def sec(i):
        start,length=rows[i][4:6]
        return b[start:start+length]
    index,=[i for i,row in enumerate(rows) if c.string(sec(idx),row[0])=='.SUNW_ctf']
    link=rows[index][6]
    layout=padded(sec(index),PIN,108394,sec(rows[link][6]) if link else b"")
    with (out/'unix-ctf-reference.txt').open('wb') as ref:
        sp.run(['ctfdump','-p',str(parent),'-t',str(file)],stdout=ref,check=True)
    reference=compare_ctf.layout(out/'unix-ctf-reference.txt')
    c.require(len(layout)==len(reference)==5)
    c.require(sum(len(r['bits']) for r in layout.values())==414)
    for k,r in layout.items():
        c.require(reference[k]==dict(r['bits'],**{'#size':r['bytes']}))
    (out/'padded-unix.json').write_text(json.dumps(dict(section=PIN,tail=108394,
        layout=layout),sort_keys=True,indent=2)+'\n')
    print('VM unix CTF section matched ctfdump with parent: 5 structures / 414 members')


if __name__=='__main__':
    probe(Path(sys.argv[1]))
