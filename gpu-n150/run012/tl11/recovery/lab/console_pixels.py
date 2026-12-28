# SPDX-License-Identifier: MIT
"""Observe the last visible text row without sending input or exporting pixels."""
from pathlib import Path
import hashlib
import json
import re
import sys

PROMPTS=('root@openindiana:~#','root@openindiana:/#','root@openindiana:/root#')
TABLE=Path(__file__).with_name('console-pixels.json')
FONTS=(12,14,16,18,20,22,24,28,32)


def fonts(base):
    for h in FONTS:
        for style in ('n','b'):
            data=(base/f'ter-u{h}{style}.bdf').read_text('latin1')
            w=int(re.search(r'^FONTBOUNDINGBOX (\d+) ',data,re.M)[1])
            glyphs={}
            for c in set(''.join(PROMPTS)):
                chunk=data.split(f'\nENCODING {ord(c)}\n',1)[1].split('ENDCHAR',1)[0]
                if f'BBX {w} {h} ' not in chunk:
                    raise ValueError('variable glyph size')
                bits=chunk.split('BITMAP\n',1)[1].splitlines()
                if len(bits)!=h:
                    raise ValueError('glyph height')
                glyphs[c]=[bytes(int(bit) for bit in bin(int(row,16))[2:].zfill(len(row)*4)[:w])
                           for row in bits]
            for prompt in PROMPTS:
                yield w,h,[b''.join(glyphs[c][i] for c in prompt) for i in range(h)]


def signatures(base):
    rows=[]
    for w,h,bitmap in fonts(base):
        left=min(row.index(1) for row in bitmap if 1 in row)
        rows.append([w,h,len(bitmap[0]),left,hashlib.sha256(b''.join(bitmap)).hexdigest()])
    return rows


def match(ppm):
    try:
        raw=Path(ppm).read_bytes()
    except OSError:
        return False
    header=re.match(rb'P6\s+(\d{1,4})\s+(\d{1,4})\s+255\s',raw)
    if not header:
        return False
    width,height=map(int,header.groups())
    if not (0<width<=2048 and 0<height<=1536 and len(raw)-header.end()==width*height*3):
        return False
    # The boot fonts are monochrome. Reject colored output as a receipt.
    red=raw[header.end()::3]
    if red!=raw[header.end()+1::3] or red!=raw[header.end()+2::3]:
        return False
    threshold=bytes([0]*128+[1]*128)
    bits=red.translate(threshold)
    if bits.count(1)>len(bits)//2:
        bits=bits.translate(bytes([1,0])+bytes(range(2,256)))
    last=bits.rfind(b'\x01')
    if last<0:
        return False
    bottom=last//width
    lines=[bits[i:i+width] for i in range(0,len(bits),width)]
    for w,h,span,left,digest in json.loads(TABLE.read_bytes()):
        if span>width or h>height:
            continue
        for y in range(max(0,bottom-h+1),min(bottom-h//2+1,height-h+1)):
            rows=lines[y:y+h]
            x=min(row.index(1) for row in rows if 1 in row)-left
            end=x+span
            if x<0 or end>width:
                continue
            if hashlib.sha256(b''.join(r[x:end] for r in rows)).hexdigest()!=digest:
                continue
            # Only blank pixels or a single rectangular cursor cell may follow.
            tail=[row[end:] for row in rows]
            nonempty=[i for i,row in enumerate(tail) if 1 in row]
            if not nonempty:
                return True
            for pad in (0,w):
                if (nonempty==list(range(nonempty[0],h)) and
                    all(tail[i].count(1)==w and tail[i][pad:pad+w]==bytes([1])*w
                        for i in nonempty)):
                    return True
    return False


if __name__=='__main__':
    print(json.dumps(signatures(Path(sys.argv[1])),separators=(',',':')))
