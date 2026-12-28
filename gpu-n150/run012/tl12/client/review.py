# SPDX-License-Identifier: MIT
"""Static review. No execution of ELF or scripts from an archive."""
import hashlib
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import zipfile


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify(read, native=True):
    # read(name) returns bytes from evidence/client/
    data = read('qualification-capture.so')
    h = hashlib.sha256(data).hexdigest()
    require(read('elf.sha256') == (h+'  qualification-capture.so\n').encode(), 'client digest')
    require(data[:7] == b'\x7fELF\x02\x01\x01' and data[16:20] == b'\x03\x00\x3e\x00', 'ET_DYN amd64')
    require(read('abi.txt') == b'LP64 LE v1 ioctl=c0e0647f frame=224 count=5 bytes=1120 receipt=240 words=3072 target=1535\n', 'client ABI')
    require(read('deny.txt') == b'No current private Iris context, BEGIN refused before ioctl.\n', 'context denial')
    require(read('synthetic.txt').startswith(b'16 synthetic cases. Private export, 1120 bytes, 3072 words,'), 'fixture results')
    require(read("stop.txt") == b"".join(b"%02d PASS RAM\n" % k for k in range(1,15)), "receipt matrix")
    if native:
        require(read('platform.txt') == b'SunOS i86pc\n14.3.0\n', 'guest platform')
        require(b'/x11/library/mesa@21.3.9-' in read('mesa.txt'), 'guest Mesa')
        lines = read('mesa.sha256').decode().splitlines()
        require(len(lines) == 4 and all(re.fullmatch(r'[0-9a-f]{64}  /usr/.+',x) for x in lines), 'guest Mesa files')
    with tempfile.TemporaryDirectory() as td:
        elf = Path(td)/'capture.so'
        elf.write_bytes(data)
        text = sp.check_output(['readelf','-W','-h','-d','--dyn-syms',str(elf)], text=True,
                               env=dict(os.environ, LC_ALL='C'))
    need = set(re.findall(r'\(NEEDED\).*?\[([^]]+)\]', text))
    expected = {'libEGL.so.1', 'libGLESv2.so.2', 'libc.so.1' if native else 'libc.so.6'}
    extra = {'libdl.so.1','libgcc_s.so.1','librt.so.1','libpthread.so.1'} if native else {'ld-linux-x86-64.so.2','libdl.so.2','libgcc_s.so.1'}
    require(expected <= need <= expected | extra, 'unexpected dependencies '+str(need))
    require(not re.search(r'\((?:RUNPATH|RPATH|TEXTREL)\)|__wrap_|save_fixture|capture_data|n150_iris_check3_v1', text), 'client isolation')
    names = {cols[7].split('@')[0]:cols[6] for row in text.splitlines()
             if len(cols:=row.split()) >= 8 and cols[0].endswith(':') and cols[0][:-1].isdigit()}
    for name in ('first_check first_capture_save first_npe_begin first_iris_bind first_iris_submission '
                 'first_rcs_retired first_npe_end first_npe_receive').split():
        require(name in names and names[name] != 'UND', 'missing '+name)
    for name in ('glDispatchCompute','eglGetCurrentDisplay','ioctl'):
        require(names.get(name) == 'UND', 'missing import '+name)
    ldd = read('ldd.txt').decode()
    require(not re.search('not found|unresolved|relocation error', ldd, re.I), 'ldd -r')
    for lib in ('libEGL.so.1','libGLESv2.so.2'):
        require(lib in ldd and (not native or '/usr/lib/mesa/amd64/'+lib in ldd), 'Mesa resolution '+lib)
    return dict(sha256=h, dependencies=sorted(need), synthetic=16, receipt_matrix=14, hardware='NOT TESTED')


if __name__ == '__main__':
    path = Path(sys.argv[1])
    if path.is_dir():
        print(verify(lambda n:(path/n).read_bytes(), sys.argv[2:] != ['linux-control']))
    else:
        with zipfile.ZipFile(path) as z:
            print(verify(lambda n:z.read('client/'+n)))
