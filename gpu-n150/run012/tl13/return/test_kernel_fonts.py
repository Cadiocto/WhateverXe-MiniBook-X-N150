# SPDX-License-Identifier: MIT
"""c893 raster fixtures for release marker detection, no guest or device."""
from pathlib import Path
import tempfile
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tl11/recovery/lab'))
import return_vm as vm


def frames(fontdir,line):
    with patch.object(vm.console_pixels,'PROMPTS',(line,)):
        for w,h,rows in vm.console_pixels.fonts(fontdir):
            bits=b''.join(bytes(9)+r+bytes(1280-9-len(r)) for r in rows)
            bits=bits.translate(bytes([0,255])+bytes(254))
            bits=(bytes(1280*12)+bits).ljust(1280*800,bytes(1))
            pixels=bytearray(len(bits)*3)
            pixels[0::3]=pixels[1::3]=pixels[2::3]=bits
            yield w,h,b'P6\n1280 800\n255\n'+pixels


def run(fontdir):
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'sample.ppm'
        cases=('SunOS Release 5.11 Version illumos-c893fd03ad 64-bit',
               'Welcome to OpenIndiana', 'Last login: Wed Dec 27')
        for i,line in enumerate(cases):
            n,changed=0,0
            for w,h,data in frames(fontdir,line):
                path.write_bytes(data)
                with patch.object(vm.release_pixels,'match',return_value=False):
                    sample=vm.kernel_probe(path)
                if 'kernel' not in sample and 'panic' not in sample:
                    text=vm.ocr(str(path),pixels=vm.magnify(path),mode=6)
                    sample.update(vm.markers(text or '',True))
                    if 'kernel' in sample:
                        print('Additional 2x OCR needed at',w,h)
                        changed+=1
                vm.check(('kernel' in sample)==(i==0),'kernel marker fixture')
                n+=1
            print('Case',i,'fonts',n,'via magnification',changed,flush=True)
            vm.check(n==21,'expected 21 c893 raster fonts')


if __name__=='__main__':
    run(Path(sys.argv[1]))
