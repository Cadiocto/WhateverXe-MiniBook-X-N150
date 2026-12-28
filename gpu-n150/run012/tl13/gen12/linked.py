#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Static proof of the classifier's location in native i915n. Never load ELF."""
import argparse
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'tl11/package'))
import review as rv
from review import require

CREATE = 'intel_device_info_driver_create'
LATE = 'intel_device_info_runtime_init_early'
CLASSIFY = 'intel_device_info_subplatform_init'
IDS = struct.pack('<5H', *range(0x46d0, 0x46d5))


def tool(*args):
    return sp.check_output(args, text=True, timeout=60, errors='replace',
                           env={'LC_ALL': 'C', 'PATH': '/usr/bin:/bin'})


def table(data, symbols, classify):
    """Match actual contents and 32-bit kernel address relocation to the same table."""
    shoff = struct.unpack_from('<Q', data, 40)[0]
    width, count, names = struct.unpack_from('<HHH', data, 58)
    require(width == 64 and 0 < names < count and shoff+64*count <= len(data), 'ELF headers')

    def section(i):
        require(0 < i < count, 'section index')
        name, kind, flags, _, offset, size = struct.unpack_from('<IIQQQQ', data, shoff+64*i)
        require(offset+size <= len(data), 'section bounds')
        return name, kind, flags, data[offset:offset+size]

    strings = section(names)[3]
    refs = []
    for line in symbols.splitlines():
        fields = line.split()
        if len(fields) != 8 or fields[7] != 'subplatform_n_ids':
            continue
        require(fields[2:5] == ['10', 'OBJECT', 'LOCAL'], 'ADL-N table symbol')
        name, kind, flags, blob = section(int(fields[6]))
        require(kind == 1 and not flags & 1 and strings[name:name+8] == b'.rodata\0', 'read-only IDs')
        off = int(fields[1], 16)
        require(blob[off:off+10] == IDS, 'ADL-N table contents')
        refs.extend(re.findall(r'R_X86_64_32S?\s+\.rodata\+' + hex(off) + r'\b', classify))
    require(len(refs) == 1, 'unique ADL-N table reference')


def inspect(path, data, moved, module):
    require(data[:7] == b'\x7fELF\x02\x01\x01' and
            struct.unpack_from('<HHI', data, 16) == (1, 62, 1), 'amd64 ET_REL')
    path.write_bytes(data)
    symbols = tool('readelf', '-Ws', path)

    def body(name):
        out = tool('objdump', '-drw', '-j', '.text', '--disassemble='+name, path)
        key = '<'+name+'>:'
        require(out.count(key) == 1, 'missing or duplicate '+name)
        return out.split(key)[1].split('\n\n', 1)[0]

    create, late = body(CREATE), body(LATE)
    table(data, symbols, body(CLASSIFY))
    parent, other = (create, late) if moved else (late, create)
    target = r'^\s*([0-9a-f]+):\s+e8(?: [0-9a-f]{2}){4}\s+callq?\s+[0-9a-f]+ <'+CLASSIFY+r'>'
    calls = list(re.finditer(target, parent, re.M))
    require(len(calls) == 1 and not re.search(target, other, re.M), 'classifier call location')
    copy = re.findall(r'R_X86_64_(?:PLT|PC)32\s+(?:memcpy|bcopy)-0x4', create)
    require(len(copy) == 1, 'one runtime copy')
    ip = '<intel_ipver_early_init>'
    require(ip in late and ip not in create, 'early IP observation moved')
    start = parent.index(copy[0] if moved else ip)
    require(start < calls[0].start(), 'classifier must follow the runtime copy or IP setup')
    if moved:
        require(re.search(r'\bmovw?\s+%(?:[a-z]{2}|r\d+w),0x[0-9a-f]+\(%r',
                          parent[start:calls[0].start()]), 'device ID store between copy and classifier')
    if module:
        names = re.findall(r'\b(i915_driver_create(?:\.isra\.\d+)?)$', symbols, re.M)
        require(len(names) == 1, 'driver create symbol')
        require(re.search(r'\bcallq?\b.*?R_X86_64_(?:PLT|PC)32\s+'+CREATE+r'-0x4',
                          body(names[0])), 'driver does not call info creation')
    fn = CREATE if moved else LATE
    syms = [row.split() for row in symbols.splitlines() if row.split()[-1:] == [fn]]
    require(len(syms) == 1, 'caller symbol')
    offset = int(calls[0][1], 16) - int(syms[0][1], 16)
    require(0 <= offset <= int(syms[0][2])-5, 'classifier outside caller')
    return dict(caller=fn, relative_offset=hex(offset), table_hex=IDS.hex())


def main(archives, review, digest):
    meta = rv.verify(review, digest)
    index = rv.obj((archives/'artifacts.json').read_bytes())
    records = rv.lookup(index, archives, meta['source'], meta['run'], meta['attempt'])
    require(meta['artifacts'] == records, 'archive set')
    reference = meta['run'] == 52351992402
    result = {}
    with tempfile.TemporaryDirectory() as work, zipfile.ZipFile(review) as image:
        path = Path(work)/'sample.elf'
        for profile in rv.PROFILES:
            moved = profile == 'paired' and not reference
            native = archives/(str(records[profile+'/native']['id'])+'.zip')
            with zipfile.ZipFile(native) as z:
                for label in rv.LABELS:
                    for mode in ('headless', 'display'):
                        prefix = f'{label}/i915n/{mode}64/'
                        key = f'{profile}/{label}/{mode}'
                        obj = rv.read(z, prefix+'obj/intel_device_info.o')
                        elf = rv.read(z, prefix+'i915n')
                        require(rv.read(image, 'profiles/'+key+'.elf') == elf, 'wrong linked ELF')
                        entry = inspect(path, obj, moved, False)
                        require(entry == inspect(path, elf, moved, True), 'changed classifier at link')
                        result[key] = dict(**entry, obj_sha256=rv.sha(obj), elf_sha256=rv.sha(elf))
    return dict(run=meta['run'], commit=meta['source']['commit'], review_sha256=digest,
                objects=result, scope='Static direct calls and ADL-N data. No GPU execution.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archives', type=Path)
    p.add_argument('review', type=Path)
    p.add_argument('digest')
    args = p.parse_args()
    print(rv.encode(main(**vars(args))).decode(), end='')
