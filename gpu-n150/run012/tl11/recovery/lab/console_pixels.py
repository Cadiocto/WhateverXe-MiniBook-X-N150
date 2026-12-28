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


def fonts(base,prompts=None):
    prompts=PROMPTS if prompts is None else prompts
    for h in FONTS:
        for style in ('n','b') + (('v',) if h in (14,16) else ('g',) if h==22 else ()):
            filename='Gallant19.bdf' if style=='g' else f'ter-u{h}{style}.bdf'
            data=(base/filename).read_text('latin1')
            w=int(re.search(r'^FONTBOUNDINGBOX (\d+) ',data,re.M)[1])
            glyphs={}
            for c in set(''.join(prompts)):
                chunk=data.split(f'\nENCODING {ord(c)}\n',1)[1].split('ENDCHAR',1)[0]
                if f'BBX {w} {h} ' not in chunk:
                    raise ValueError('variable glyph size')
                bits=chunk.split('BITMAP\n',1)[1].splitlines()
                if len(bits)!=h:
                    raise ValueError('glyph height')
                glyphs[c]=[bytes(int(bit) for bit in bin(int(row,16))[2:].zfill(len(row)*4)[:w])
                           for row in bits]
            for prompt in prompts:
                yield w,h,[b''.join(glyphs[c][i] for c in prompt) for i in range(h)]


def signatures(base):
    rows=[]
    for w,h,bitmap in fonts(base):
        left=min(row.index(1) for row in bitmap if 1 in row)
        rows.append([w,h,len(bitmap[0]),left,hashlib.sha256(b''.join(bitmap)).hexdigest()])
    return rows


def _why(trace, reason):
    if trace is not None:
        trace['reason']=reason


def raster(ppm, trace=None):
    try:
        raw=Path(ppm).read_bytes()
    except OSError:
        _why(trace, 'read')
        return False
    header=re.match(rb'P6\s+(\d{1,4})\s+(\d{1,4})\s+255\s',raw)
    if not header:
        _why(trace, 'header')
        return False
    width,height=map(int,header.groups())
    if not (0<width<=2048 and 0<height<=1536 and len(raw)-header.end()==width*height*3):
        _why(trace, 'geometry-or-size')
        return False
    # On a color console, use the exact majority RGB background.
    # Treat any differing channel as ink. Never threshold away a dim line.
    one=bytes([1])*256
    bits=0
    for ch in range(3):
        values=raw[header.end()+ch::3]
        hist=values[::31]
        bg=max(set(hist),key=hist.count)
        table=one[:bg]+bytes(1)+one[bg+1:]
        bits|=int.from_bytes(values.translate(table),'little')
    bits=bits.to_bytes(width*height,'little')
    if trace is not None:
        trace['background_permille']=bits.count(0)*1000//len(bits)
    if bits.count(1)*2>=len(bits):
        _why(trace, 'foreground-majority')
        return False
    return [bits[i:i+width] for i in range(0,len(bits),width)]


def bottom_row(lines, trace=None):
    """Magnify the last complete stripe. Preserve every non-background pixel."""
    if not lines:
        return None
    ink=[i for i,row in enumerate(lines) if 1 in row]
    if not ink:
        _why(trace, 'blank')
        return None
    last=first=ink[-1]
    while first>0 and 1 in lines[first-1]:
        first-=1
    height=last-first+1
    if trace is not None:
        trace['height']=height
    if not 6<=height<=32:
        _why(trace, 'height')
        return None
    rows=lines[first:last+1]
    x=min(row.index(1) for row in rows)
    right=max(row.rindex(1) for row in rows)+1
    if trace is not None:
        trace['width']=right-x
    if not 80<=right-x<=480:
        _why(trace, 'width')
        return None
    # Add a white border but never crop between visible characters.
    w=4*(right-x)+40
    edge=bytes([255])*20
    blank=bytes([255])*(20*w)
    raw=bytearray(f'P5\n{w} {height*4+40}\n255\n'.encode()+blank)
    lut=(bytes([255])*4,bytes(4))
    for row in rows:
        raw.extend((edge+b''.join(lut[v] for v in row[x:right])+edge)*4)
    return bytes(raw)+blank


def match(ppm):
    lines=raster(ppm)
    if not lines:
        return False
    width,height=len(lines[0]),len(lines)
    bits=b''.join(lines)
    last=bits.rfind(b'\x01')
    if last<0:
        return False
    bottom=last//width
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
