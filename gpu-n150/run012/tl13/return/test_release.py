# SPDX-License-Identifier: MIT
"""Test the complete kernel prefix even when both OCR passes fail."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_kernel_fonts as k
vm=k.vm


def test(fontdir):
    vm.check(vm.release_pixels.templates()==vm.release_pixels.signatures(fontdir),'pinned signatures')
    wanted=vm.release_pixels.PREFIX+'Version illumos-c893fd03ad 64-bit'
    cases=(wanted, wanted.replace('5.11','5.12'),wanted.replace('5.11 ','5.110'),
           'Last login: Wed Dec 27', 'Welcome to OpenIndiana', 'history '+wanted)
    count=0
    with tempfile.TemporaryDirectory() as td,patch.object(vm,'ocr',return_value=None):
        path=Path(td)/'sample.ppm'
        for i,line in enumerate(cases):
            for w,h,data in k.frames(fontdir,line):
                path.write_bytes(data)
                sample=vm.kernel_probe(path)
                vm.check(('kernel' in sample)==(i==0),'kernel fixture %s %s %s'%(i,w,h))
                vm.check(('raster-release' in sample)==(i==0),'evidence type')
                count+=1
                if i==0:
                    with patch.object(vm,'ocr',return_value='panic: stopped'):
                        vm.check(vm.kernel_probe(path)=={'panic'},'panic precedence')
                    count+=1
    print(count,'release and panic checks passed without OCR assistance')


if __name__=='__main__':
    test(Path(sys.argv[1]))
