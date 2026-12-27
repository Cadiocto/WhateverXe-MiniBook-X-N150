# SPDX-License-Identifier: MIT
"""Compile the uninstrumented Mesa front-buffer patch on its original map path."""
import subprocess as sp
import sys
from pathlib import Path

here, out = map(Path, sys.argv[1:])
assert __debug__
sys.path.insert(0, str(here))
import front12

old = front12.OLD
parts = front12.front11.parts((old / 'upstream/dri_sw_winsys.c').read_bytes()).decode()
source = (old / 'front11.c').read_text()
anchor = 'assert(result==(mode?expected:0xff00ff));'
assert source.count(anchor) == 1
for fixed in (False, True):
    (out / 'front_map11.h').write_text(front12.transform(parts) if fixed else parts)
    (out / 'front.c').write_text(source.replace(anchor, 'assert(result==expected);')
                                   if fixed else source)
    sp.run(['gcc', '-std=c11', '-O1', '-Wall', '-Wextra', '-Werror', '-no-pie',
            '-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-o', out / 'front',
            out / 'front.c'], check=True)
    records = sp.check_output([out / 'front'], text=True, timeout=30).splitlines()
    assert len(records) == 4
    expected = ('case=0 gets=1 puts=1 overwritten=0/10' if fixed else
                'case=0 gets=11 puts=0 overwritten=10/10')
    assert records[0] == expected, records
    assert all(r.endswith('overwritten=0/10') for r in records[1:])
    print('GL_FRONT map/unmap, array loader', 'TL09' if fixed else 'upstream', records[0])
