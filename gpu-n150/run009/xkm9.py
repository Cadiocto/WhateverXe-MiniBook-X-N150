"""Little-endian XKM v15 oracle for the single offline map9.xkb fixture.

Derive the complete wire representation from the section definitions. This
is deliberately not a generic XKB parser or an installed keyboard profile.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

INPUT = Path(__file__).with_name('map9.xkb')
SOURCE_SHA = 'fff9ee2e56b26e5b334dbd9087957b74e901e3ac638032527cc99571668ef848'
EXPECTED = 'dd14c89b0afbd0ee2e95f255f4c23188a4662590ed9c6bca9930cbe443680eb3'


def check(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def string(text):
    data = struct.pack('<H', len(text)) + text
    return data + bytes(-len(data) % 4)


def fixture(*, legacy_preserve_pad=0):
    """XKMformat.h with the libX11 1.8.14 canonical types absent from map9."""
    check(sha(INPUT.read_bytes()) == SOURCE_SHA, 'unexpected XKB source')
    keys = range(8, 256)
    common = string(b'test')
    header = bytes((keys.start, keys.stop-1, 0, 0))
    keycodes = common + header + b''.join(b'AC01' if k == 38 else bytes(4) for k in keys)
    # name, real mods, number of levels, (level, mods) pairs, preserve masks, names
    table = [
        (b'ONE_LEVEL', 0, 1, (), (), (b'Any',)),
        (b'TWO_LEVEL', 1, 2, ((1, 1),), (), ()),
        (b'ALPHABETIC', 3, 2, ((1, 1), (1, 2)), (0, 2), ()),
        (b'KEYPAD', 1, 2, ((1, 1), (1, 0)), (), ()),
    ]
    types = common + struct.pack('<Hxx', len(table))
    for name, mask, width, entries, preserve, levels in table:
        types += struct.pack('<BBHBBBx', mask, width, 0, len(entries), len(levels), bool(preserve))
        for level, mods in entries:
            types += struct.pack('<BBH', level, mods, 0)
        types += string(name)
        for mask in preserve:
            types += struct.pack('<BBH', mask, legacy_preserve_pad, 0)
        types += b''.join(string(n) for n in levels)
    # Explicit type for group 1 and XK_a. All other symbol maps are empty.
    ac01 = bytes((1, 1, 0, 1)) + string(b'ONE_LEVEL') + struct.pack('<I', 0x61)
    symbols = common + header + b''.join(ac01 if k == 38 else bytes(4) for k in keys)
    sections = [(4, keycodes), (0, types), (2, symbols)]
    present = sum(1 << tag for tag, _ in sections)
    info = struct.pack('<IBBBBHH', 0x786b6d0f, 22, keys.start, keys.stop-1,
                       len(sections), present, 0)
    toc = body = b''
    for tag, content in sections:
        pos = len(info) + 8*len(sections) + len(body)
        desc = struct.pack('<HHHH', tag, 1, 8+len(content), pos)
        toc += desc
        body += desc + content
    return info + toc + body


def historical(ev):
    """Verify U04 against two independently serialized candidates. No VM payloads."""
    rows = json.loads((ev/'r8-trials.json').read_bytes())
    runtime = (ev/'r9-runtime.json').read_bytes()
    check(json.loads((ev/'request.json').read_bytes())['stage'] == 'R9-U04' and
          rows['relocate']['status'] == 'FAIL' and rows['relocate']['error'] == 'moved XKB' and
          sha(runtime) == rows['relocate']['runtime_sha256'], 'U04 evidence')
    first = fixture(legacy_preserve_pad=0xf6)
    moved = fixture(legacy_preserve_pad=0xfa)
    clean = fixture()
    check(sha(first) == rows['server9']['xkm'] and sha(moved) == json.loads(runtime)['xkm']
          and sha(clean) == EXPECTED, 'U04 reconstruction')
    diff = [i for i in range(len(clean)) if len({first[i], moved[i], clean[i]}) > 1]
    check(diff == [1149, 1153], 'U04 offsets')
    return dict(stage='R9-U04', result='FAIL', original_files_archived=False,
                evidence='reconstruction matched both recorded SHA-256 digests',
                length=len(clean), source=SOURCE_SHA, map9=sha(first), moved9=sha(moved),
                zero_padded=sha(clean), byte_offsets=diff, field='ALPHABETIC preserve xkmModsDesc.pad',
                values=[0xf6, 0xfa], non_padding_differences=0)


if __name__ == '__main__':
    print(json.dumps(historical(Path(sys.argv[1])), indent=2, sort_keys=True))
