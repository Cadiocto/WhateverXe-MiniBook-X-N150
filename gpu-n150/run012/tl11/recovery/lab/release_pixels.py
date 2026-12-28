# SPDX-License-Identifier: MIT
"""Exact left-aligned SunOS kernel release marker in a c893 console."""
import functools
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import console_pixels as pixels

PREFIX='SunOS Release 5.11 '
TABLE=Path(__file__).with_name('release-pixels.json')


def signatures(base):
    out=[]
    for w,h,rows in pixels.fonts(base,(PREFIX,)):
        span=len(rows[0])
        left=min(row.index(1) for row in rows if 1 in row)
        top=next(i for i,row in enumerate(rows) if 1 in row)
        bottom=max(i for i,row in enumerate(rows) if 1 in row)
        context=b''.join(rows)
        out.append([w,h,span,left,top,bottom,hashlib.sha256(context).hexdigest()])
    return out


def match(ppm):
    lines=pixels.raster(ppm)
    if not lines:
        return False
    height,width=len(lines),len(lines[0])
    # Test the first ink of the prefix. Taller suffix glyphs may already
    # have set pixels outside its span on the previous scanline.
    first=[r.find(b'\1') for r in lines]
    for i,x in enumerate(first):
        if x<0:
            continue
        for w,h,span,left,top,bottom,digest in templates():
            y=i-top
            if (span!=len(PREFIX)*w or y<0 or y+h>height or
                first[y+bottom]<0 or x>width-span+w):
                continue
            start=min(v for v in first[y:y+h] if v>=0)-left
            if start<0 or start+w*len(PREFIX)>width or x>=start+span:
                continue
            if top and 0<=first[i-1]<start+span:
                continue
            block=b''.join(row[start:start+span] for row in lines[y:y+h])
            if hashlib.sha256(block).hexdigest()==digest:
                return True
    return False


@functools.lru_cache(maxsize=1)
def templates():
    return json.loads(TABLE.read_text())


if __name__=='__main__':
    print(json.dumps(signatures(Path(sys.argv[1])),separators=(',',':')))
