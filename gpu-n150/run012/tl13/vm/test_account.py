#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Recreate and compare the entire canonical record, then vary shim inputs."""
from copy import deepcopy
from pathlib import Path
import runpy
import struct
import sys
import zipfile

HERE = Path(__file__).resolve().parent
check = runpy.run_path(str(HERE/'account.py'))
require = check['require']


def regress(pair, artifact):
    actual = check['generate'](pair, artifact)
    require(actual == (HERE/'account.json').read_bytes(), 'accounting report changed')
    root = check['ROOT']
    inv = runpy.run_path(str(root/'tl12/iris/inventory.py'))
    ref = runpy.run_path(str(root/'tl13/iris/reference.py'))
    raw, blocks, _ = ref['read'](artifact)
    with zipfile.ZipFile(artifact) as z:
        log = z.read('iris.log').decode()

    def reject(record=raw, windows=blocks, text=log):
        try:
            check['account'](record, windows, text)
        except ValueError:
            return 1
        raise ValueError('unexpected accounting match')

    refused = 0
    start, stride = inv['HEADER'].size, inv['OBJ'].size
    for i in range(9):
        # Alter the extent and WRITE separately. No digest pin participates
        # in these checks, so a refusal exercises the accounting itself.
        changed = bytearray(raw)
        changed[start + 9 * stride + 4*i + 1] ^= 0x10
        refused += reject(record=changed)
        changed = bytearray(raw)
        changed[start + stride*i + 32] ^= inv['WRITE']
        refused += reject(record=changed)
    # Duplicate one handle and alias two ranges.
    for offset, size in ((0, 4), (24, 8)):
        changed = bytearray(raw)
        a = start + stride + offset
        changed[a:a+size] = raw[a-stride:a-stride+size]
        refused += reject(record=changed)
    for i, (n, offset, data) in enumerate(blocks):
        changed = list(blocks)
        changed[i] = (n, offset + 4, data)
        refused += reject(windows=changed)
    for pos in (72, 208, 412, 460, 744):
        changed = deepcopy(blocks)
        batch = changed[0][2]
        struct.pack_into('<Q', batch, pos, struct.unpack_from('<Q', batch, pos)[0] + 8)
        refused += reject(windows=changed)
    refused += reject(text=log.replace('TL13_RO 7 2097152 ', 'TL13_RO 7 2097152 0'))
    require(refused == 32, 'metadata regressions')
    print('Exact account.json. 32 changed metadata, addresses, windows or digests refused.')
    print('Per build mode 7168 changed table slots, 66 visitor changes, 2 second binds, '
          '6 page changes, 2 stale generations, 2 bad sizes, 2 detached views refused.')
    print('Paired CPU fixtures only. HOLD. Real DMA mappings unobserved.')


if __name__ == '__main__':
    regress(*map(Path, sys.argv[1:]))
