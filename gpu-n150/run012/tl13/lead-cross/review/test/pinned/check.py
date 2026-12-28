#!/usr/bin/env python3
"""Compare OI Iris #6 BO metadata against Renku TL18-R, entirely in host memory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('renku', type=Path, help='Haiku-GPU root at 0012e2aa')
cli.add_argument('oi', type=Path, help='WhateverXe-MiniBook-X-N150 root at b546bb99')
cli.add_argument('--asan', action='store_true', help='also enable AddressSanitizer')
args = cli.parse_args()
if not __debug__:
    raise SystemExit('Run Python without -O')
root = Path(__file__).resolve().parent
inputs = json.loads((root / 'inputs.json').read_text())
with tempfile.TemporaryDirectory(prefix='n150-host-') as tmp:
    work = Path(tmp)
    for path, digest in inputs.items():
        repo = args.oi if path.startswith('gpu-n150/') else args.renku
        data = (repo / path).read_bytes().replace(b'\r\n', b'\n').rstrip(b'\n') + b'\n'
        actual = hashlib.sha256(data).hexdigest()
        if actual != digest:
            raise SystemExit(f'Source differs from snapshot: {path} (got {actual})')
        dest = work / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    cpp = (work / 'tests/run002-iris/file.cpp').read_text()
    objects = json.loads((work / 'gpu-n150/run012/tl13/vm/account.json').read_text())['iris']['objects']
    assert [o['index'] for o in objects] == list(range(9))
    assert all(int(o['exclusive_end'], 16) - int(o['gva48'],16) == 4096 * o['pages'] for o in objects)
    assert sum(o['pages'] for o in objects) == 725
    def seq(key):
        return ', '.join(str(o[key]) for o in objects)
    # Extend only the test double for CPU memory areas. Leave NativeRcsFile.h untouched.
    cpp = cpp.replace('*file,*other;', '*file;').replace('areas[8]', 'areas[16]')
    cpp = cpp.replace('i<8;', 'i<16;').replace('id<8 ', 'id<16 ')
    stub = (root / 'provider.inc').read_text()
    cases = (root / 'cases.inc').read_text()
    cpp = cpp[:cpp.index('Event submit(')] + stub + cpp[cpp.index('Event observe('):]
    cases = cases.replace('@VA@',seq('gva48')).replace('@FLAGS@',seq('flags')).replace('@PAGES@',seq('pages'))
    cpp = cpp[:cpp.index('Gem a{4095')] + cases
    (work / 'compare.cpp').write_text(cpp)
    cxx = os.environ.get('CXX','g++')
    sanitize = 'address,undefined' if args.asan else 'undefined'
    flags = [cxx, '-std=c++17','-Wall','-Wextra','-Werror','-O2',
             '-fsanitize=' + sanitize, '-fno-sanitize-recover=all','-fno-omit-frame-pointer',
             '-no-pie','-Iexperiments/run002/kernel','-Iexperiments/run002','-Iexperiments/run002/rcs',
             '-Itests/run002-buffer-lab','-Itests/run002-mock']
    print('Host checks with ' + sanitize, flush=True)
    for source in ('tests/run002-iris/file.cpp', 'compare.cpp'):
        subprocess.run(flags + [source, '-o', 'check'], cwd=work, check=True)
        subprocess.run(['./check'], cwd=work, check=True)
