"""Resolve the one additional internal relocation using the native inventories."""
from collections import Counter
from pathlib import Path
import json
import sys
from compare import same


def rows(path):
    return [w[:5] for w in map(str.split,path.read_text().splitlines())
            if len(w)>=5 and w[0].startswith('R_AMD64_')]


def entry(root,name):
    new = root/'isolated'
    rel = rows(new/name/'elfdump-r.txt')
    def counts(entries):
        return Counter((w[0],w[3],w[4]) for w in entries)
    old = counts(rows(root/name/'elfdump-r.txt'))
    kind = ('R_AMD64_32S','.rela.text','.rodata')
    same(counts(rel)==old+Counter([kind]),name+' relocation classes, sections or symbols')
    nm = [[v.strip() for v in l.split('|')] for l in (new/name/'nm.txt').read_text().splitlines()]
    section = {r['index']:r for r in json.loads((new/(name+'-sections.json')).read_text())}
    def local(label,expected,segment):
        found = [w for w in nm if len(w)==8 and w[7]==label]
        same(len(found)==1 and found[0][3:5]==[expected,'LOCL'],name+' '+label)
        w = found[0]
        offset,size = int(w[1]),int(w[2])
        s = section[int(w[6])]
        same(s['name']==segment and 0<=offset<offset+size<=s['size'],name+' '+segment)
        return offset,size
    start,n = local('n150_decide','FUNC','.text')
    table,size = local('legacy.2','OBJT','.rodata')
    same(size==183*2,'legacy array length')
    inside = [w for w in rel if w[3]=='.rela.text' and start<=int(w[1],16)<start+n]
    same(len(inside)==1 and counts(inside)==Counter([kind]),name+' reference')
    offset = int(inside[0][1],16)
    same(int(inside[0][2],16)==table and offset+4<=start+n,name+' addend')
    return dict(symbol='n150_decide',start=hex(start),bytes=n,relocation=kind[0],
                site=hex(offset),target='legacy.2',rodata_offset=hex(table),table_bytes=size)


def audit(root):
    return {k:entry(root,k) for k in ('headless','display')}


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2,sort_keys=True))
