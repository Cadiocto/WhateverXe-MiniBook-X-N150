#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the two actual Gate functions. Model only external calls, no hardware."""
from pathlib import Path
import subprocess as sp
import tempfile
import sys
import hashlib

here = Path(__file__).resolve().parent
gate = Path(sys.argv[1]).resolve()/'usr/src/uts'
h = (gate/'common/sys/ddi_impldefs.h').read_text()
s = (gate/'i86pc/io/immu_dvma.c').read_text()


def block(data, begin, end):
    assert data.count(begin) == 1, begin
    start = data.index(begin)
    return data[start:data.index(end, start)] + '\n'


def func(name):
    return block(s, name+'(', '\n}')+'\n}\n'


with tempfile.TemporaryDirectory() as temp:
    w = Path(temp)
    types = (block(h, 'typedef struct npe_token {', 'extern int npe_display_isolate(')
             + block(h, 'typedef struct npe_retire {', 'extern int i_ddi_npe_view_v1(')
             + block(s, 'typedef struct immu_isolation {', 'static boolean_t immu_console_valid('))
    functions = func('static boolean_t\nimmu_cold_witness')
    if 'immu_witness_match(' in s:
        functions += func('static boolean_t\nimmu_witness_match')
    functions += func('int\ni_ddi_npe_retire_v2')
    print('Gate functions', hashlib.sha256(functions.encode()).hexdigest(), flush=True)
    (w/'types.h').write_text(types)
    (w/'stop.h').write_text(functions)
    assert sys.argv[2] in ('before', 'after')
    sp.run(['gcc', '-Wall', '-Wextra', '-Werror', '-O2', '-fsanitize=address,undefined',
            '-fno-sanitize-recover=all', '-fno-pie', '-no-pie', '-std=c11', '-I'+temp,
            '-D'+sys.argv[2].upper(), here/'test.c', '-o', w/'test'], check=True)
    sp.run([w/'test'], check=True, timeout=30)
