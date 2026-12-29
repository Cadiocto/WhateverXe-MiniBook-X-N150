# SPDX-License-Identifier: MIT
"""Relate Mesa's aux-map sources to the final, merged CPU NOOP lists."""
import json
import runpy
import sys
from pathlib import Path

inv = runpy.run_path(str(Path(__file__).resolve().parents[2]/'tl12/iris/inventory.py'))
check = inv['check']


def audit(raw, lines):
    shape = inv['decode'](raw)
    header, obj = inv['HEADER'], inv['OBJ']
    h = header.unpack_from(raw)
    expected = (f'CPU shim EXECBUFFER2 #1 flags={h[9]:#x} context={h[10]} '
                f'objects={h[2]} bytes={h[4]} fences={h[7]}')
    final = {}
    for o in shape['objects']:
        handle, _, _, _, va, flags, _, _ = obj.unpack_from(raw, header.size + o['index'] * obj.size)
        final[handle] = (va, o['pages'] * 4096, flags, o)
    passes, pending = [], []
    for line in lines:
        if line.startswith('TL13_AUX'):
            fields = line.split()
            check(len(fields) == 8 and fields[0] == 'TL13_AUX' and fields[7] == 'aux-map', 'origin')
            ctx, i, count, key, va, size = (int(s, 0) for s in fields[1:7])
            check(ctx == h[10] and i == len(pending) and i < count <= h[2], 'context or list')
            check(key in final and all(row['handle'] != key for row in pending), 'backing')
            base, length, flags, o = final[key]
            check((base, length) == (va, size) and o['role'] == 'iris' and not o['writable'], 'final BO')
            pending.append(dict(handle=key, count=count, index=o['index'], pages=o['pages'],
                                flags=hex(flags), gva48=hex(base % (1 << 48))))
        elif line.startswith('CPU shim EXECBUFFER2'):
            check(line == expected and pending and all(x['count'] == len(pending) for x in pending),
                  'incomplete aux-map or different dispatch')
            passes.append(pending)
            pending = []
    check(not pending and len(passes) == 2 and passes[0] == passes[1], 'paired evidence')
    return dict(source='Mesa CPU NOOP only', context=h[10], passes=len(passes), record=shape['sha256'],
                objects=passes[0], dispatch_pages=shape['pages'], live_dma_pages_confirmed=0)


if __name__ == '__main__':
    raw, log = map(Path, sys.argv[1:])
    print('TL13_AUX_VERIFIED ' + json.dumps(audit(raw.read_bytes(), log.read_text().splitlines()),
                                            sort_keys=True))
