"""Decode the fixed XKM fixture with the upstream reader, without an X server."""
import argparse
import json
from pathlib import Path
import subprocess as sp
import tarfile
import tempfile
from xkm9 import check, sha, fixture, historical, EXPECTED

HERE = Path(__file__).resolve().parent
READER = '4bd6b78183b909c50ba805300b57582a5cae3e597380310140c8f3c1e04c05a1'
DECODED = 'f0c2300cdd867d6c0818778a248bf7a54b9e9cbe89796b99e293224c2bcf6e62'
# Input fixture offsets, byte before/after, expected change in the reader output.
CONTROLS = [
    (176, 65, 66, 'AC01', 'BC01'),
    (1132, 1, 0, 'level 1 mods 2/2/0', 'level 0 mods 2/2/0'),
    (1152, 2, 0, 'preserve 2/2/0', 'preserve 0/0/0'),
    (1336, 97, 98, 'symbol 97', 'symbol 98'),
]


def run(args, base):
    pin = json.loads((HERE.parent/'run008/deps.json').read_text())['libxkbfile']
    lib = base/pin['root']
    source = args.sources/(lib.name+'.tar.xz')
    check(sha(source.read_bytes()) == pin['sha256'], 'libxkbfile archive')
    with tarfile.open(source) as tar:
        tar.extractall(base, filter='data')
    check(sha((lib/'src/xkmread.c').read_bytes()) == READER, 'reader source')
    env = dict(PATH='/usr/bin:/bin', LC_ALL='C', HOME=str(base))

    def cmd(*line):
        return sp.check_output(line, cwd=base, env=env, timeout=100, text=True)
    cc = ['gcc', '-m64', '-D_GNU_SOURCE', '-I'+str(args.include.resolve()),
          '-I'+str(lib/'include'), '-I'+str(lib/'include/X11/extensions')]
    so = base/'libxkbfile.so.1'
    reader = base/'reader'
    cmd(*cc, '-O2', '-DHAVE_STRNDUP', '-DHAVE_UNLOCKED_STDIO', '-fPIC', '-shared',
        '-Wl,-soname,libxkbfile.so.1', '-Wl,-z,defs', '-o', so,
        *sorted((lib/'src').glob('*.c')), '-l:libX11.so.6')
    cmd(*cc, '-O2', '-Wall', '-Wextra', '-Werror', HERE/'xkm_read9.c', '-L'+str(base),
        '-Wl,-rpath,$ORIGIN', '-l:libxkbfile.so.1', '-l:libX11.so.6', '-o', reader)
    check(str(so) in cmd('ldd', reader), 'reader library')
    print(lib.name, 'xkmread.c', READER)

    def decode(label, raw, expected):
        path = base/'input.xkm'
        path.write_bytes(raw)
        output = cmd(reader, path)
        check(sha(output.encode()) == expected, label+' semantics')
        print(label, sha(raw), 'decoded', expected)
        return output

    old = historical(args.u04)
    plain = fixture()
    check(sha(plain) == EXPECTED, 'fixture')
    reference = decode('zero', plain, DECODED)
    print(reference, end='')
    for name, pad in zip(('map9', 'moved9'), old['values']):
        raw = fixture(legacy_preserve_pad=pad)
        check(sha(raw) == old[name], 'reconstruction')
        check(decode('U04-reconstructed-'+name, raw, DECODED) == reference, 'U04 semantics')
    for off, before, after, key, value in CONTROLS:
        check(plain[off] == before and reference.count(key) == 1, 'control position')
        raw = plain[:off]+bytes([after])+plain[off+1:]
        changed = reference.replace(key, value)
        check(decode('control-'+str(off), raw, sha(changed.encode())) == changed != reference,
              'missed change')
    if args.native:
        for name in ('map9.xkm', 'moved9.xkm'):
            raw = (args.native/name).read_bytes()
            check(raw == plain, 'native XKM payload')
            check(decode('VM-'+name, raw, DECODED) == reference, 'native semantics')
    print('XkmReadFile PASS, no X display or physical input')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', type=Path)
    parser.add_argument('u04', type=Path)
    parser.add_argument('--native', type=Path)
    parser.add_argument('--include', type=Path, default=Path('/usr/include'))
    with tempfile.TemporaryDirectory() as tmp:
        run(parser.parse_args(), Path(tmp))
