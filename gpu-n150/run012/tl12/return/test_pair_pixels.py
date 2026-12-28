#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Real OCR of c893 synthetic screens. No child VM, physical device, login or guest data."""
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tl11/recovery/lab'))
import return_vm as vm


def page(cells,w,h,mode):
    width,height=1280,800
    cursor=[bytes([1])*w]*h
    current=[r+bytes(w)+c for r,c in zip(cells,cursor)]
    if mode=='prompt':
        lines=current
    elif mode=='cursor':
        lines=cursor
    else:
        suffix=[bytes([1])*mode] if type(mode)==int else cursor
        lines=cells+[bytes(1)]*4+suffix
    rows=[bytes(width)]*(height-len(lines)-8)
    for r in lines:
        rows.append(bytes(7)+r+bytes(width-7-len(r)))
    rows.extend([bytes(width)]*8)
    bits=b''.join(rows).translate(bytes([0,255])+bytes(254))
    pixels=bytearray(len(bits)*3)
    pixels[0::3]=pixels[1::3]=pixels[2::3]=bits
    return f'P6\n{width} {height}\n255\n'.encode()+pixels


def verify(pages):
    with tempfile.TemporaryDirectory() as td:
        seen={'kernel','os'}
        data={'mode':'cold','single_overlay':True}
        proc=SimpleNamespace(poll=lambda:None)
        captures=[]
        def command(guest,cmd,**kwargs):
            if cmd=='query-status':
                return {'running':True,'status':'running'}
            assert cmd=='screendump'
            p=Path(kwargs['filename'])
            assert not p.exists()
            p.write_bytes(pages[len(captures)])
            captures.append(time.monotonic())
        with patch.object(vm,'qmp',side_effect=command):
            while len(captures)<2:
                if captures:
                    time.sleep(.45)
                ok=vm.sample_screen(proc,Path(td),data,seen,time.monotonic()+15)
                assert ok
        assert len(captures)==2
        return vm.goal('cold',seen),data


def test(fontdir):
    for w,h in ((14,28),(11,22)):
        cells=next(c for x,y,c in vm.console_pixels.fonts(fontdir) if x==w and y==h)
        for a,b in [('prompt','prompt'),('prompt','cursor'),('prompt','history'),
                    ('history','history'),('cursor','cursor'),(1,1),(w,w)]:
            accepted,data=verify([page(cells,w,h,mode) for mode in (a,b)])
            print(w,h,a,b,'accepted',accepted,'pair_ms',data.get('last_pair_ms'),flush=True)
            assert accepted is (a==b=='prompt')
            if accepted:
                assert data['confirmed_pre_ocr_pair'] and data['live_first_frames']==1


if __name__=='__main__':
    test(Path(sys.argv[1]))
