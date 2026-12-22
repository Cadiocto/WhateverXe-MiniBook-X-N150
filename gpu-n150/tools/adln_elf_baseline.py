#!/usr/bin/env python3
"""Read only archived R10-K02 reports, never a kernel or a module."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SHA = 'cd3d78c1e28e93c18b1a0bfea2d2d5993e6e170f35f9bdff66e9e8ace4af8500'
MATRIX = 'd1b840652d5433e40502c8ad71e0da4d7db46a83181df4713aadca905a63f556'
DRM = 'f65a9df3079f57a8479cd1d966bcd400e5def710'
MODULES = ('headless', 'display', 'drm_core', 'linuxkpi', 'drm_helpers',
           'drm_kms', 'cdrmnull', 'rdrmnull', 'linuxkpi_selftest',
           'drm_helpers_test', 'virtio_gpu')


def need(ok, what):
    if not ok:
        raise SystemExit('FAIL ' + what)


def symbols(z, name):
    lines = z.read(name + '-readelf-symbols.txt').decode().splitlines()
    # Ignore the unnamed zero entry and use full names, never substring search.
    fields = [line.split() for line in lines]
    return [s for s in fields if len(s) >= 8 and s[0].rstrip(':').isdigit()]


def exported(rows, name, kind='FUNC'):
    return {tuple(s[1:7]) for s in rows if s[7] == name and s[3:6] == [kind, 'GLOBAL', 'DEFAULT']
            and s[6].isdigit() and int(s[2]) > 0}


def audit(z, names):
    files = z.namelist()
    sums = z.read('SHA256SUMS.txt').decode().splitlines()
    need(len(sums) == 374 and len(files) == len(set(files)) == 375, 'inventory')
    seen = set()
    for line in sums:
        digest, member = line.split('  ', 1)
        need(hashlib.sha256(z.read(member)).hexdigest() == digest, member)
        seen.add(member)
    need(seen == set(files) - {'SHA256SUMS.txt'}, 'coverage')
    meta = json.loads(z.read('manifest.json'))
    pin = json.loads(z.read('pins.json'))
    need(meta['RUN_ID'] == '50477305481' and meta['RUN_ATTEMPT'] == '1'
         and meta['SHA'] == '62979af4781ef7416d59694345f3d2d27968e8ae', 'run identity')
    need(pin['drm'] == DRM and pin['ddi'] == 'e82e75d406275cb4a0bf5c23e294d87c37a9a96c'
         and pin['linux'] == '8d3ae59288f1e7d58d76558a6ee96d533bc5019f', 'pins')
    print('R10-K02 50477305481 attempt 1 artifact 17305922164', meta['SHA'])
    print('SHA256', SHA, '374 hashes OK, report text only, before RUN012')
    tables = {m: symbols(z, m) for m in MODULES + ('unix', 'specfs', 'genunix')}
    for sym in names:
        kind = 'OBJECT' if sym == 'drm_debug' else 'FUNC'
        need(len(exported(tables['drm_core'], sym, kind)) == 1, 'drm_core ' + sym)
    print('drm_core GLOBAL DEFAULT defined: 142 FUNC, 1 OBJECT drm_debug')
    rel = {}
    seen = set()
    index = {n: [] for n in names}
    for mod in MODULES:
        hdr = z.read(mod + '/elfdump-e.txt').decode()
        need(all(tag in hdr for tag in ('ELFCLASS64', 'EM_AMD64', 'ET_REL')), mod)
        entries = z.read(mod + '/elfdump-r.txt').decode().splitlines()
        rel[mod] = Counter(row.split()[-1] for row in entries if row.lstrip().startswith('R_AMD64_'))
        imports = {s[7] for s in tables[mod] if s[6] == 'UND' and s[7] in names}
        linked = {n for n in imports if rel[mod][n] > 0}
        seen.update(linked)
        for n in linked:
            index[n].append('%s=%d' % (mod, rel[mod][n]))
        print('%s: facade imports=%d, with named relocation=%d' % (mod, len(imports), len(linked)))
    print('Distinct facade names with an external named relocation:', len(seen))
    print('No such evidence for:', ', '.join(sorted(names - seen)))
    for mod in ('headless', 'display'):
        need(not any(s[7].startswith('adln_') for s in tables[mod]), mod + ' ADL-N')
        providers = dict(line.split('\t') for line in z.read(mod + '/resolution.tsv').decode().splitlines())
        for sym in ('pci_read_config_word', 'pci_read_config_dword', 'alloc_pages'):
            need(providers[sym] == 'linuxkpi' and rel[mod][sym] and
                 exported(tables['linuxkpi'], sym), mod + ' ' + sym)
            print(mod, sym, 'named relocations', rel[mod][sym], 'provider linuxkpi')
        print(mod, 'no adln_* symbol; adlp_adln_ids is a different name')
    for sym in ('specfind', 'makespecvp'):
        need(all(exported(tables[m], sym) for m in ('unix', 'specfs')), sym)
        need(rel['drm_core'][sym] and any(s[7] == sym and s[6] == 'UND'
             for s in tables['drm_core']), 'drm_core ' + sym)
        print('drm_core', sym, 'named relocations', rel['drm_core'][sym], 'definitions unix + specfs')
    for m in ('cdrmnull', 'rdrmnull'):
        need(rel[m]['drm_illumos_gem_add_backing'] > 0, m + ' backing reference')
    for line in z.read('generated/target/check/facade-gcc.out').decode().splitlines():
        if line.startswith(('size drm_gem_object ', 'size drm_gem_object_funcs ',
                            'offset drm_gem_object.__core ')):
            print('archived C layout', line)
    print('Per-name relocation counts, excluding self references. Data references also count.')
    for n in sorted(names):
        print(n, ' '.join(index[n]) or '-')
    print('No inference about execution, current module bytes, private layouts or target binding.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Supply R10-K02 evidence ZIP 17305922164')
    matrix = (ROOT / 'evidence/run012/c15-source-contract-matrix.json').read_bytes()
    need(hashlib.sha256(matrix).hexdigest() == MATRIX, 'C15 source record')
    funcs = {r['name'] for r in json.loads(matrix)['entries']}
    need(len(funcs) == 142 and 'drm_debug' not in funcs, 'functions')
    archive = Path(sys.argv[1])
    need(hashlib.sha256(archive.read_bytes()).hexdigest() == SHA, 'R10-K02 evidence ZIP')
    with zipfile.ZipFile(archive) as evidence:
        audit(evidence, funcs | {'drm_debug'})
