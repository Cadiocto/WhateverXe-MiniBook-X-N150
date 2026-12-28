#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Negative controls on copies of text from the pinned #21 Linux archive."""
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_host as host


def reject(reason, func, *args):
    try:
        func(*args)
    except ValueError as exc:
        if str(exc).startswith(reason):
            return
        raise
    raise RuntimeError('accepted ' + reason)


def test(root, source):
    run, artifact, _, digest = host.PINS[21]
    path = root / str(run) / (str(artifact) + '.zip')
    host.require(host.rv.file_digest(path) == digest, 'unexpected archive')
    with zipfile.ZipFile(path) as z:
        def read(name):
            return host.rv.read(z, name)
        rows = host.subset(host.rv.checksums(read('inputs.sha256')), 'ddi')
        host.ddi(rows)
        reject('DDI receipt', host.ddi, {**rows, 'Cargo.lock': '0'*64})
        reject('DDI receipt', host.ddi, {k: v for k, v in rows.items() if k != 'Cargo.lock'})
        for label in host.rv.LABELS:
            prefix = 'paired-' + label + '/'
            for name, old, new, error in (
                ('headless.map', b'LOAD ', b'LOST ', prefix+'headless LOAD'),
                ('display.map', prefix.encode(), b'stock-A0/', prefix+'display LOAD'),
                ('linuxkpi.nm', b' U bcmp', b' U memcmp', 'LinuxKPI comparator'),
                ('linuxkpi.nm', b' T lkpi_npe_receipt_v1', b' W lkpi_npe_receipt_v1', 'private symbols'),
                ('headless.nm', b' U lkpi_npe_snapshot_v1', b' T lkpi_npe_snapshot_v1', 'private symbols'),
                ('display.nm', b' T i915n_check3_cancel', b' U i915n_check3_cancel', 'private symbols'),
                ('objects.sha256', b'i915_gem_execbuffer.o', b'wrong.o', prefix[:-1]+' object sequence'),
            ):
                def edited(key):
                    data = read(key)
                    if key == prefix + name:
                        host.require(old in data, 'bad fixture')
                        return data.replace(old, new)
                    return data
                reject(error, host.groups, edited, 'paired', source / label)
    print('16 rejected: DDI rows, map inputs, LinuxKPI comparator, private nm bindings, object paths')


if __name__ == '__main__':
    test(*(Path(x).resolve() for x in sys.argv[1:]))
