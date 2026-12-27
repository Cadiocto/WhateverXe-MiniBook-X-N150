"""Build the c893 host replay from pinned Gate source only. No pool access."""
import argparse
import hashlib
import io
from pathlib import Path
import subprocess as sp
import sys
import tarfile
import tempfile

here = Path(__file__).resolve().parent
old = here.parents[1] / 'tl10/recovery'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('gate', type=Path, nargs='?', help='pinned Git checkout')
parser.add_argument('--archive', type=Path, help='exact 28-file TL10 source archive')
args = parser.parse_args()
if (args.gate is None) == (args.archive is None):
    parser.error('specify the Gate checkout or --archive, not both')
pin = 'c893fd03ad8b8be59f62b9f3a1573835ff5b1b67'
archive_sha256 = '553e8b547a1a973a20e2c42331272a24afd0f80aaedc1a4cddf9fdbe8ccd2b27'
manifest = (old / 'sources.sha1').read_text()
if hashlib.sha256(manifest.encode()).hexdigest() != '0828c11f59813040921705949876db7a9d010dc92341be1d62bc79b3863e44f5':
    raise SystemExit('unexpected TL10 manifest')


def snapshot(source):
    if args.archive is not None:
        p = args.archive
        if p.is_symlink() or not p.is_file() or p.stat().st_size > 2**20:
            raise SystemExit('expected a regular TL10 source archive')
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != archive_sha256:
            raise SystemExit('unexpected TL10 archive')
        # Both invocations also verify each Git blob. They read this copy
        # throughout, including when a removable source is disconnected.
        source.write_bytes(data)
        return
    gate = args.gate.resolve(strict=True)
    if not gate.is_dir():
        raise SystemExit('expected Git checkout or --archive')
    head = sp.check_output(['git', 'rev-parse', 'HEAD'], cwd=gate, text=True).strip()
    if head != pin:
        raise SystemExit('unexpected gate')
    with tarfile.open(source, 'w:xz') as out:
        for line in manifest.splitlines():
            sha, rel = line.split()
            p = gate / rel
            if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(gate):
                raise SystemExit('not pinned file: ' + rel)
            data = p.read_bytes()
            if hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest() != sha:
                raise SystemExit('wrong source: ' + rel)
            entry = tarfile.TarInfo(rel)
            entry.size = len(data)
            out.addfile(entry, io.BytesIO(data))


def splice(body, site, replacement):
    if body.count(site) != 1:
        raise SystemExit('unexpected TL10 harness layout')
    return body.replace(site, replacement)


with tempfile.TemporaryDirectory() as name:
    temp = Path(name)
    source = temp / 'pinned.tar.xz'
    snapshot(source)
    sp.run(['bash', old / 'check.sh', source], check=True)
    (temp / 'sources.sha1').write_text(manifest)
    extractor = (old / 'check.py').read_text()
    reader = "    function('libsa/zfs/zfsimpl.c', 'nvlist_t *\\nvdev_read_bootenv(') +\n"
    site = "    function(zfs, 'int\\nzfs_get_bootenv(')"
    (temp / 'check.py').write_text(splice(extractor, site, reader + site))
    original = (old / 'loader.c').read_text()
    # Add cut points only to the fixture. The pinned Gate routines stay
    # byte-for-byte identical. The volatile environment dies with the child.
    before, after = (here / 'restart.inc').read_text().split('/* TL11 MAIN */')
    original = splice(original, 'typedef struct { bool once; } nvlist_t;',
                      'typedef struct { bool once; uint64_t vbe_version; '
                      'char vbe_bootenv[8]; } nvlist_t;')
    # Replace the TL10 first-readable-label stub with the pinned reader.
    stub = 'static nvlist_t *vdev_read_bootenv(vdev_t *vd)'
    start = original.index(stub)
    end = original.index('\n}', start) + 2
    original = splice(original, original[start:end], '')
    site = 'static int vdev_label_write('
    original = splice(original, site, before + site)
    site = '    if (!lost_write) labels[l] = *be;'
    original = splice(original, site, site + '\n    if (trial_disk) trial_disk[l] = labels[l];\n    checkpoint(l + 1);')
    site = '    if (remove_failed) return EIO;'
    original = splice(original, site, '    checkpoint(0);\n' + site)
    site = '    puts("HOST ONLY.'
    (temp / 'loader.c').write_text(splice(original, site, after + site))
    # Restrict the large stdout transcript. Compiler and sanitizer diagnostics
    # stay on stderr. A nonzero child exit is always fatal.
    log = temp / 'transcript'
    with log.open('wb') as f:
        sp.run([sys.executable, '-IB', temp / 'check.py', source], stdout=f, check=True)
    rows = [line for line in log.read_text().splitlines() if line.startswith('c893 RAM: ')]
    if rows != [
        'c893 RAM: 65536 schedules, 9920 repeat, 10880 delayed, 4096 clean volatile returns',
        'c893 RAM: 21 interrupted probes, 19 stale keys, 42 isolated selections, 0 fallback writes',
        'c893 RAM: 4 delayed choices after two normal selections, 2 unknown states rejected',
        'c893 RAM: invalid first payload hides later bootonce until next read, no fallback on import failure',
    ]:
        raise SystemExit('unexpected replay result')
    print(*rows, sep='\n')
