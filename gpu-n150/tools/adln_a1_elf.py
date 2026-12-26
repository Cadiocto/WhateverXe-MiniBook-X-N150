#!/usr/bin/env python3
"""Read-only symbol/inventory check. No compiler, linker, loader or GPU operations."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PLAN = {
    'headless': 'fbd4b851341086d23ae13bbb9eb4a98a7d9b7e2daf1823db1c48ddf15ceb2f1c',
    'display': '8658387f934771479cca7c553608d4f7ee792182f88e8e1713017c7928f9323b',
}
ARCHIVE = 'cd3d78c1e28e93c18b1a0bfea2d2d5993e6e170f35f9bdff66e9e8ace4af8500'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected():
    entries = {}
    for h in sorted((ROOT / 'memory').glob('adln_*.h')):
        names = set(re.findall(r'^int (adln_\w+)\(', h.read_text(), re.M))
        require(names, h.name)
        entries['obj/illumos/' + h.stem + '.o'] = names
    require(len(entries) == 7 and sum(map(len, entries.values())) ==
            len(set().union(*entries.values())) == 17, 'header inventory changed')
    return entries


def table(text):
    rows = [line.split() for line in text.splitlines()]
    result = [s for s in rows if len(s) >= 8 and s[0].endswith(':') and s[0][:-1].isdigit()]
    require(len(result) > 0, 'missing full symbol table')
    return result


def imports(rows):
    return {s[7] for s in rows if s[6] == 'UND'}


def check_defs(rows, want):
    found = [s[7] for s in rows if s[7].startswith('adln_') and s[3:5] == ['FUNC', 'GLOBAL']
             and s[6].isdigit() and int(s[2]) > 0]
    require(len(found) == len(set(found)) and set(found) == want,
            'ADL-N external functions differ: ' + str(sorted(set(found) ^ want)))


def check_module(rows, dyn, label, want, *, deny_attach=False):
    deps = {'misc/drm_core', 'misc/linuxkpi', 'misc/drm_helpers'}
    if label == 'display':
        deps.update({'misc/drm_kms', 'misc/gfx_private'})
    actual = [line.split()[-1] for line in dyn.splitlines() if ' NEEDED ' in line]
    require('SUNW_KMOD' in dyn and len(actual) == len(deps) and set(actual) == deps,
            'kernel tag or dependency change')
    require({'pci_read_config_word', 'pci_read_config_dword'} <= imports(rows),
            'missing expected i915n PCI reads')
    if deny_attach:
        require(not any(s[7] == 'lkpi_pci_attach' for s in rows),
                'TL01 requires an i915n ELF without lkpi_pci_attach')
    else:
        require('lkpi_pci_attach' in imports(rows), 'missing expected i915n attach import')
    require(not any(s.startswith('adln_') for s in imports(rows)), 'unresolved ADL-N function')
    require(any(s[7] == 'i915_driver_probe' and s[3] == 'FUNC' and s[6].isdigit()
                for s in rows), 'missing i915 driver')
    check_defs(rows, want)


def baseline(path):
    require(sha(path) == ARCHIVE, 'expected R10-K02 evidence 17305922164')
    names = set().union(*expected().values())
    with zipfile.ZipFile(path) as z:
        for label in PLAN:
            rows = table(z.read(label + '-readelf-symbols.txt').decode())
            dyn = z.read(label + '/elfdump-d.txt').decode()
            check_module(rows, dyn, label, set())
            try:
                check_module(rows, dyn, label, names)
            except ValueError as exc:
                require(str(exc).startswith('ADL-N external functions differ:'), str(exc))
                print(label, 'R10-K02 baseline accepted, refused as A1: 17 functions absent')
            else:
                raise ValueError('negative control did not fail')
    print('Archived controls only. Native A0/A1 not tested.')


def dump(tool, *args):
    return subprocess.check_output([tool, *args], env=dict(os.environ, LC_ALL='C'), text=True)


def symbols(path, kmod=False):
    require(path.is_file() and not path.is_symlink(), 'missing regular ELF ' + str(path))
    with path.open('rb') as f:
        h = f.read(64)
    require(len(h) == 64 and h[:7] == b'\x7fELF\x02\x01\x01'
            and struct.unpack_from('<HH', h, 16) == (1, 62), 'not ELF64 LE AMD64 ET_REL')
    if kmod:
        require(h[7] == 6, 'not Solaris OSABI')
    return table(dump('readelf', '-W', '-s', path))


def inspect(out, label, inventory, units, *, deny_attach=False):
    require(out.is_dir(), 'missing build output')
    files = {f.relative_to(out).as_posix() for f in (out / 'obj').rglob('*.o')}
    require(files == inventory, 'wrong object set: ' + str(sorted(files ^ inventory)))
    for name in sorted(files):
        path = out / name
        deps = path.with_suffix('.d')
        require(deps.is_file() and not deps.is_symlink(), 'missing dependency file ' + name)
        text = deps.read_text()
        rows = symbols(path)
        check_defs(rows, units.get(name, set()))
        if deny_attach:
            require(not any(s[7] == 'lkpi_pci_attach' for s in rows),
                    'unexpected TL01 attach symbol in ' + name)
        if name in units:
            source = 'illumos/' + path.stem + '.c'
            require(any(t == source or t.endswith('/' + source) for t in text.split()),
                    'wrong dependency: ' + source)
            print(label, name, sha(path), sorted(units[name]))
        else:
            require('adln_' not in text and not any(s[7].startswith('adln_') for s in rows),
                    'unexpected consumer or inclusion ' + name)
    elf = out / 'i915n'
    rows = symbols(elf, True)
    check_module(rows, dump('elfdump', '-d', elf), label, set().union(*units.values()),
                 deny_attach=deny_attach)
    print(label, 'objects', len(files), 'module SHA256', sha(elf))
    return imports(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--historical', type=Path, help='R10-K02 original evidence archive')
    mode.add_argument('--variant', choices=PLAN)
    for k in ('plan', 'base', 'candidate'):
        parser.add_argument('--' + k, type=Path)
    parser.add_argument('--tl01-deny-attach', action='store_true',
                        help='require TL01 deny-all objects and final i915n for both source trees')
    opt = parser.parse_args()
    if opt.historical:
        require(not any([opt.plan, opt.base, opt.candidate, opt.tl01_deny_attach]), 'mixed modes')
        baseline(opt.historical)
        return
    require(all([opt.plan, opt.base, opt.candidate]), 'need --plan --base --candidate')
    require(opt.base.resolve() != opt.candidate.resolve(), 'separate A0 and A1 required')
    listing = opt.plan / (opt.variant + '.objects')
    require(sha(listing) == PLAN[opt.variant], 'invalid object plan')
    files = set(listing.read_text().splitlines())
    units = expected()
    require(units.keys() <= files, 'inventory missing ADL-N units')
    old = inspect(opt.base, opt.variant, files - units.keys(), {}, deny_attach=opt.tl01_deny_attach)
    new = inspect(opt.candidate, opt.variant, files, units, deny_attach=opt.tl01_deny_attach)
    require(old == new, 'review changed imports: ' + str(sorted(old ^ new)))
    print('Static inventory and named symbols match. Review link map, relocations, ABI and guards separately.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        raise SystemExit('STOP ' + str(err))
