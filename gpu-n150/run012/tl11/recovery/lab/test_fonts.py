# SPDX-License-Identifier: MIT
"""Reproduce the full-line matcher with the pinned c893 console sources."""
from pathlib import Path
import json
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import console_pixels as pixels


def test(fontdir):
    assert json.loads(pixels.TABLE.read_text())==pixels.signatures(fontdir)
    palettes=[(b'\0\0\0',b'\0\0\x23'),(b'\xff\xee\xcc',b'\xaa\xff\xff')]
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'frame.ppm'
        def draw(rows,ok,colors=(bytes(3),bytes([255])*3)):
            nonlocal count
            width=len(rows[0])
            header=f'P6\n{width} {len(rows)}\n255\n'.encode()
            path.write_bytes(header+b''.join(colors[v] for v in b''.join(rows)))
            assert pixels.match(path) is ok,(count,width,len(rows),ok)
            count+=1
        for w,h,rows in pixels.fonts(fontdir):
            for left,right,ok in ((0,0,True),(0,1,True),(1,0,False),(0,2,False)):
                draw([bytes([left])+r+bytes(w)+bytes([1])*(w*right) for r in rows],ok)
            draw(rows+[bytes(len(rows[0]))]*3+[rows[-h//2]],False)
            broken=rows.copy()
            broken[h//2]=bytes([1-rows[h//2][0]])+rows[h//2][1:]
            draw(broken,False)
            for colors in palettes:
                for cursor in (0,w):
                    binary=[bytes(18)+r+bytes(w)+bytes([1])*cursor+bytes(41) for r in rows]
                    empty=bytes(len(binary[0]))
                    lines=[empty]*5+binary+[empty]*4+binary+[empty]*2
                    draw(lines+[empty],True,colors)
                    draw(lines+[bytes([1])*len(empty)],False,colors)
    assert count==882
    print(count,'synthetic full-screen console checks passed')


if __name__=='__main__':
    test(Path(sys.argv[1]))
