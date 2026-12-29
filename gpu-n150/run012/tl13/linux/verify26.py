#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline verification of Linux #26 with optional full comparison to #25.
Usage: python3 -IB verify26.py ART PAIR26 [PAIR25]. No archive code is run.
"""
from pathlib import Path
import io
import re
import shutil
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_host as host
from review_host import ROOT, git, measure_export, require, rv

PINS = {
    25: (52372273115, 18081254906, 'bee48f32d8a4456468d56e40fdc32720b8f3cc5e',
         '93373937f05787c265dbd33c79e118d0f111367f68e86a77b01254fcf801f03b'),
    26: (52463215638, 18121585113, '084fcd6d8be84ed674f7f67a5dee2668c46a1e50',
         '58d6b9dbd42fce0cda97f5bdfd7200ee7fc2c9aaca84235abb0aeb069f0aa9f8')}
RUNNER = '/home/runner/work/' + 'WhateverXe-MiniBook-X-N150/' * 2
UNITS = {'A0': [158, 292], 'A1': [165, 299]}
ABI = {
    'paired': [(28, 12, 162, 1), (0, 0, 2, 1), (0, 0, 2, 0), (2, 15, 70, 1), (2, 5, 30, 1)],
    'stock': [(2, 1, 14, 1), (0, 0, 2, 1), (0, 0, 2, 0), (0, 5, 22, 1), (0, 5, 22, 1)]}
MODES = ('linuxkpi', 'drm_helpers', 'drm_kms', 'headless', 'display')
PREFIXES = ('lkpi_npe_', 'i_ddi_npe_', 'drm_illumos_npe_', 'i915n_check3_',
            'drm_illumos_gem_private_', 'lkpi_drm_private_')
SINGLES = {'lkpi_pci_private_drm', 'lkpi_pci_publish_private', 'mod_hold_dev_by_major',
           'mod_rele_dev_by_major', 'drm_illumos_gem_revoke_mappings'}


def controls(n):
    logs = {
        'consumed': 'Partial arm retained, ticket, revoke and owner busy, exactly one release\n' +
                    ''.join(f'late={i} retry=-5 stops=1 pins=1 refs=1 contexts=1\n'
                            for i in range(1, 8 if n == 26 else 7)),
        'cancel': 'Watchdog: immediate admission cutoff, no BEGIN, contended lock, STOP retry, stale and incomplete release rejected\n',
        'contract': '16 CHECK-3 range and VMA changes refused before verification\n'
                    'CHECK-3 visitor, DMA and VMA identity: changes in valid on all 3 pages and duplicate emission refused\n'
                    'CHECK-3 rejected changes in observe and final valid on all 3 pages, no publication\n'
                    'CHECK-3 host: 27 admission refusals, one-shot, syncobj, retire retry, STOP refs passed\n',
        'irq': 'Guarded irq_work. STOP before, during detach and in notification, pending HWSP, late replay passed.\n',
        'poststop': 'Private remove: MSI, INTx, block MSI, 72 refusals, retry before STOP, no repeated DDI release, GT/GGTT/scratch/MMIO order, detach only after success. RAM only.\n',
        'private': 'Private role: public control, 21 prepare and 38 register refusals, one owner snapshot, no replay. No device.\n',
        'words': 'GEM host readback: 2 clean, 6144 corrupt words rejected, 96 STOP positions, busy, pending, missing reservation, 3 lease losses, 3 wrong kmap pages, fence and read errors passed\n',
        'halt': 'Auxiliary GuC: late G2H before reset, after reset and on retry rejected, stale RUNNING rejected. RAM only.\n'
                'Headless GT: 3 streamers, three observations including after GGTT restore, 88 refusals and 6 changed retries, no extra STOP, wake references balanced. RAM only.\n'}
    return {f'{label}-{role}.log': text.encode() for label in rv.LABELS for role, text in logs.items()}


def load(n, art):
    run, artifact, head, digest = PINS[n]
    folder = art / str(run)
    index = rv.obj((folder/'artifacts.json').read_bytes())
    meta, = index['artifacts']
    wf = meta['workflow_run']
    require(index['total_count'] == 1 and wf['id'] == run and wf['head_sha'] == head and
            wf['head_branch'] == rv.BRANCH and wf['repository_id'] == wf['head_repository_id'] == rv.REPO_ID
            and meta['id'] == artifact and meta['name'] == f'TL11-Linux-{run}-1' and
            meta['expired'] is False and meta['digest'] == 'sha256:'+digest, 'artifact source')
    data = (folder/f'{artifact}.zip').read_bytes()
    require(len(data) == meta['size_in_bytes'] and rv.sha(data) == digest, 'ZIP size or digest')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = rv.inventory(archive)
        require(len(files) == len(archive.infolist()) == 87, 'archive inventory')
        rows = {name: rv.read(archive, name) for name in files}
    parent = git(ROOT, 'show', '-s', '--format=%P', head)
    request = rv.TL + '/linux/request.txt'
    require(re.fullmatch('[a-f0-9]{40}', parent) and
            git(ROOT, 'diff', '--name-only', parent, head, '--', ':/') == request and
            rv.git(ROOT, 'show', head+':'+request) == (parent+'\n').encode() and
            rows['input'] == (head+'\n'+parent+'\n').encode(), 'isolated request')
    print(n, run, artifact, digest, 'trigger', head, 'source', parent)
    return rows


def sources(n, stage, files):
    head = PINS[n][2]
    specs = [line.split() for line in git(ROOT, 'show', head+':'+rv.TL+'/trees.txt').splitlines()]
    trees = {key: tree for key, _, tree in specs}
    require(len(specs) == 4 and set(trees) == {'A0', 'A1', 'ddi', 'gate'} and
            trees['ddi'] == host.tl04_ddi.NEW_TREE, 'tree receipt')
    info = rv.obj(files['profile.json'])
    modules = {k: trees[k] for k in ('A0', 'A1', 'ddi')}
    symbols = dict.fromkeys(('genunix', 'i915n', 'iommulib', 'linuxkpi', 'npe', 'rootnex', 'vgatext'), [])
    symbols['drm_core'] = ['drm_illumos_gem_revoke_mappings', 'drm_illumos_npe_register']
    require(info['symbols'] == symbols and info['inputs'] == trees and info['module_trees'] == modules and
            info['profile'] == 'stock' and info['gate_cppflags'] == '' and
            info['pin'] == rv.GATE and info['gate_files_checked'] is True and
            info['native_executed'] is False and info['units'] == info['units_checked'] == UNITS,
            'profile')
    log = files['stage.log'].decode().splitlines()
    locks = 'A0/A1 locks, paired DDI sources and modes verified ' + host.tl04_ddi.EXPORT
    require(log[-8:-2] == [f'{k} {a} -> {b} verified' for k, a, b in specs] + [locks]*2 and
            rv.obj(log[-2].encode()) == info and log[-1] == f'TL11 verified stock {modules}' and
            rv.sha(files['gcc']) == '4e26705702c3c00d307474389eb2fd8c889bf7ed6ffffa42752451273708c1f9',
            'stage or compiler')
    local = {'profile.json': rv.sha(files['profile.json'])}
    for key, count in (('A0', 1590), ('A1', 1605), ('ddi', 164), ('gate', 20)):
        tree, total, manifest = measure_export(stage/key)
        rows = rv.checksums(manifest)
        require(total == count, key+' count')
        local.update({key+'/'+path: value for path, value in rows.items()})
        if key == 'gate':
            # The pinned tree precedes injection of the generated PCI header.
            require(rows[host.HEADER] == '71887bf369eb7e25cc7630eaf7392da54e1a328cab7390753dbccdea6ba91a8b',
                    'PCI header')
            originals = {p: blob for blob, p in (line.split() for line in
                         git(ROOT, 'show', head+':gpu-n150/run012/tl06/source/gate-blobs.sha1').splitlines())}
            overlay = {p: [blob, rows[p]] for p, blob in originals.items() if p.endswith(('.c', '.h'))}
            require(set(rows) == set(originals) | {host.HEADER} and info['overlay'] == overlay, 'Gate overlay')
            with tempfile.TemporaryDirectory() as work:
                tmp = Path(work)
                for path in originals:
                    (tmp/path).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(stage/key/path, tmp/path)
                tree = measure_export(tmp)[0]
        elif key == 'ddi':
            host.ddi(rows)
        else:
            require(manifest == files[key+'.sha256'], key+' manifest')
        require(tree == trees[key], key+' source tree or file modes')
        print(key, tree, total, 'files')
    exact = ''.join(f'{local[p]}  {p}\n' for p in sorted(local, key=Path)).encode()
    require(len(local) == 3380 and exact == files['inputs.sha256'], 'complete input manifest')
    return local


def check_logs(n, files):
    for name, expected in controls(n).items():
        require(files[name] == expected, name+' exact controls')


def private_abi(profile, mode):
    # Explicit name/type projection of tl11/ci/linkage.py. Neither visibility
    # nor ELF type can be reconstructed from the runner's nm -g records.
    gem = {'drm_illumos_gem_private_ready', 'drm_illumos_gem_private_finish'}
    wrappers = {'lkpi_drm_private_done', 'lkpi_drm_private_init'}
    definitions, references = set(), set()
    if mode == 'linuxkpi':
        definitions = wrappers
        references = {'drm_illumos_gem_private_init'}
        if profile == 'paired':
            entries = ('accept bind cancel cutoff data_alloc data_discard dormant drain_command '
                       'gem_collect gem_current gem_visit prepare probe probe_check3 probe_epoch '
                       'probe_owner quiesce receipt_v1 remove_result shutdown snapshot_v1 '
                       'submit unbind unbinding')
            definitions |= {'lkpi_npe_'+s for s in entries.split()}
            definitions |= {'lkpi_pci_private_drm', 'lkpi_pci_publish_private'}
            references |= gem | {'drm_illumos_npe_register', 'mod_hold_dev_by_major', 'mod_rele_dev_by_major'}
            references |= {'i_ddi_npe_'+s for s in ('bar_v1', 'buffer_v1', 'data_v1',
                                                   'dma_free_checked', 'retire_v2', 'view_v1')}
    if mode in ('headless', 'display'):
        references = gem | wrappers | {'drm_illumos_gem_revoke_mappings'}
        if profile == 'paired':
            definitions = {'i915n_check3_cancel', 'i915n_check3_reserve'}
            if mode == 'headless':
                calls = ('bind cutoff gem_current probe_epoch probe_owner quiesce '
                         'remove_result snapshot_v1 unbind unbinding')
                references |= {'lkpi_npe_'+s for s in calls.split()}
    return {('T', s) for s in definitions} | {('U', s) for s in references}


def abi(files, group, profile):
    log = files[group+'.log'].decode().splitlines()
    for mode, counts, line in zip(MODES, ABI[profile], log[8:], strict=True):
        exports, imports, rows, elf = counts
        expected = (f'{profile} {mode} {exports} exports, {imports} imports, '
                    f'{rows} row and {elf} ELF negative controls passed')
        require(line == expected, group+' '+mode+' ABI counters')
        symbols = [tuple(row.split()[-2:]) for row in files[group+'/'+mode+'.nm'].decode().splitlines()]
        require(len(set(name for _, name in symbols)) == len(symbols), group+' duplicate symbol')
        private = {(kind, sym) for kind, sym in symbols if sym.startswith(PREFIXES) or sym in SINGLES}
        require(private == private_abi(profile, mode) and
                sorted(kind for kind, _ in private) == ['T']*exports + ['U']*imports,
                group+' '+mode+' ABI bindings')


def check_map(files, group, mode, objects):
    text = files[group+'/'+mode+'.map'].decode()
    top = RUNNER+group+'/'
    require([s for s in text.splitlines() if s.startswith('LOAD')] ==
            ['LOAD '+top+p for p in objects if p.startswith(mode+'/')] and
            [s for s in text.splitlines() if s.startswith('OUTPUT')] ==
            [f'OUTPUT({top}{mode}.host.o elf64-x86-64)'], group+' '+mode+' map')


def verify(n, files, stage):
    check_logs(n, files)
    local = sources(n, stage, files)
    objects = {}
    seen = {'gcc', 'input', 'inputs.sha256', 'profile.json', 'stage.log', 'A0.sha256', 'A1.sha256',
            *controls(n)}
    for label in rv.LABELS:
        for profile in rv.PROFILES:
            group = profile+'-'+label

            def read(name):
                seen.add(name)
                return files[name]

            rows = host.groups(read, profile, stage/label)
            abi(files, group, profile)
            for mode in host.matrix.inventory(stage/label):
                check_map(files, group, mode, rows)
            objects[group] = rows
    require(seen == files.keys() and sum(map(len, objects.values())) == 2212, 'archive coverage')
    print('3380 inputs, 2212 object records, 28 maps, 28 nm, 16 test logs. STOP late=1..'+
          ('7' if n == 26 else '6')+', retry=-5 stops=1 pins=1 refs=1 contexts=1')
    return local, objects


def changed(old, new):
    require(old.keys() == new.keys(), 'different inventory')
    return {path for path in old if old[path] != new[path]}


def compare(old, new, first, last):
    prev, before = first
    curr, after = last
    base = 'usr/src/contrib/linux/drivers/gpu/drm/i915/'
    touched = ('gem/i915_gem_execbuffer.c', 'i915_driver.c', 'i915n_binding.inc',
               'i915n_check3.h', 'i915n_check3.inc', 'i915n_exec.inc', 'i915n_guard.inc')
    require(changed(prev, curr) == {'profile.json'} | {
        label+'/'+base+path for label in rv.LABELS for path in touched}, 'source delta')
    print('25 -> 26: profile.json and 7 sources per variant:', ', '.join(touched))
    expected = {'input', 'inputs.sha256', 'profile.json', 'stage.log'}
    for label in rv.LABELS:
        expected.update({label+'.sha256', label+'-consumed.log'})
        for profile in rv.PROFILES:
            group = profile+'-'+label
            expected.update({group+'.log', group+'/objects.sha256'})
            delta = changed(before[group], after[group])
            required = {mode+'/'+base.removeprefix('usr/src/')+path[:-1]+'o'
                        for mode in ('headless', 'display') for path in touched[:2]}
            if profile == 'paired':
                require(required <= delta and rv.sha('\n'.join(sorted(delta)).encode()) ==
                        '411202057ef7b374e858260dd1870e27c586731196774d02719ffde8e2118f5e',
                        'paired object path delta')
                expected.update({f'{group}/{mode}.{ext}' for mode in ('headless', 'display')
                                 for ext in ('map', 'nm')})
            else:
                require(required == delta, 'stock object path delta')
            rows = [files[group+'.log'].splitlines() for files in (old, new)]
            require([i for i, (a, b) in enumerate(zip(*rows, strict=True)) if a != b] == [6, 7],
                    'expected only headless and display link hashes to change')
            print(group, 'changed object records', len(delta), 'headless',
                  sum(p.startswith('headless/') for p in delta),
                  'display', sum(p.startswith('display/') for p in delta))
    require(changed(old, new) == expected, 'unexpected archive difference')
    for name in old:
        if name.endswith('.nm'):
            bindings = [[row.split()[-2:] for row in files[name].splitlines()] for files in (old, new)]
            require(bindings[0] == bindings[1], name+' global symbol change')
    print('All 28 ordered nm name/type lists unchanged. 4 paired maps and nm addresses changed.')


def main(art, pair26, pair25=None):
    files = load(26, art)
    current = verify(26, files, pair26)
    if pair25:
        old = load(25, art)
        compare(old, files, verify(25, old, pair25), current)
    print('Linux host records only. No ELF bodies, native qualification or GPU execution.')


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
