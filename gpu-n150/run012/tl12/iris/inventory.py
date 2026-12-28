#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded decoder of the CPU shim's amd64 snapshot. Never a GPU verdict."""
from hashlib import sha256
import json
from pathlib import Path
from struct import Struct, unpack_from
import sys

# Target handle, drm_i915_gem_execbuffer2, drm_i915_gem_exec_fence.
HEADER = Struct('<IQIIIIIIQQQQII')
OBJ = Struct('<IIQQQQQQ')
LIMIT = 16
WRITE, WIDE, PIN, ASYNC, CAPTURE = 4, 8, 16, 64, 128


def check(ok, issue):
    if not ok:
        raise ValueError(issue)


def decode(raw):
    check(len(raw) >= HEADER.size, 'header')
    target, ptr, n, start, used, dr1, dr4, nf, fp, flags, ctx, ext, signal, kind = HEADER.unpack_from(raw)
    check(2 <= n <= LIMIT and len(raw) == HEADER.size + n * (OBJ.size + 4), 'extent')
    check(target and not (ptr or start or dr1 or dr4 or fp or ext), 'shape')
    check(0 < ctx < 1 << 32 and used and flags == 0xc1801, 'exec')
    check(nf == 1 and signal and kind == 2, 'signal')
    handles = set()
    ranges = []
    objects = []
    for i in range(n):
        h, nr, reloc, align, va, f, r1, r2 = OBJ.unpack_from(raw, HEADER.size + i * OBJ.size)
        size, = unpack_from('<I', raw, HEADER.size + OBJ.size*n + 4*i)
        check(h and h not in handles and not (nr or reloc or r1 or r2), 'identity')
        handles.add(h)
        check((f & (WIDE | PIN)) == WIDE | PIN and
              not f & ~(WRITE | WIDE | PIN | ASYNC | CAPTURE), 'flags')
        base = va & ((1 << 48) - 1)
        canonical = base | (((1 << 16) - 1) << 48 if base & (1 << 47) else 0)
        check(va == canonical and not base % 4096 and size and not size % 4096, 'address')
        check(not align or (not align & (align-1) and not base % align), 'alignment')
        end = base + size
        check(end <= 1 << 48 and all(end <= lo or base >= hi for lo, hi in ranges), 'alias')
        ranges.append((base, end))
        if not i:
            check(not f & WRITE and h != target and used <= size, 'batch')
        if h == target:
            check(size == 12288 and (f & (WRITE | ASYNC)) == WRITE | ASYNC, 'target')
        objects.append(dict(index=i, role='batch' if not i else 'target' if h == target else 'iris',
                            pages=size // 4096, writable=bool(f & WRITE),
                            asynchronous=bool(f & ASYNC), capture=bool(f & CAPTURE)))
    check(target in handles, 'missing target')
    return dict(source='CPU shim only', sha256=sha256(raw).hexdigest(),
                batch_bytes=used, pages=sum(o['pages'] for o in objects), objects=objects)


if __name__ == '__main__':
    with Path(sys.argv[1]).open('rb') as stream:
        data = stream.read(HEADER.size + LIMIT * (OBJ.size + 4) + 1)
    print('SHIM_INVENTORY ' + json.dumps(decode(data), sort_keys=True))
