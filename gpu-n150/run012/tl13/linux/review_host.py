#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline review of pinned TL13 Linux runs. No archive member is executed."""
from pathlib import Path
import re
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / sub) for sub in ('tl06', 'tl11/package', 'tl11/linux')]
from restore import copy_gate, measure_export, git, require
import tl04_ddi
import review as rv
import matrix

PINS = {
    24: (52363936296, 18076739869, '4007a9f52e6d12cbf1dec4730d63c902c18b8cbf',
         'ff5d2a4cc3f46f5d9ce5ed518a40319103155b8e4daf53bc6d2222134bdda2f7'),
    23: (52362911356, 18078531952, 'd7b81c0d540da164ae7abf5dcc9618f5c11ffc62',
         '1a5d649d565cd6b7a83a57b6dc748356dea0b7bee341453c024a42d753ef2de0'),
    22: (52356723267, 18077370193, '111da9276c8985547895cbe7b5d0d69c2e7f5c9a',
         'ab12c02e3767e4b6029e83f846d897b1c05d27c719e702621e26d58dc06e80dd'),
    20: (52343747086, 18070426927, '28892883253f0b7f3612ad4652930dbbbde2ae64',
         '711133bd8237544ab7f93e001f375ca053a7fb802b446f21556bfa382ddd87e8'),
    21: (52348776825, 18073236352, 'cd47b81671c49d8eaee602f634c1cfad299cfdfc',
         'c523fa5a584b961d47d8834d1364bed3e010f740dc2e1ac15b1a88eea52d62f9')}
HEADER = 'usr/src/common/pci/pci_strings.h'
PATCHES = ('tl06/source/gate.diff', 'tl07/gate/gate.diff', 'tl09/gate.diff',
           'tl10/gate.diff', 'tl11/gate.diff', 'tl11/iommu/gate.diff',
           'tl11/iommu/drain.diff', 'tl11/iommu/view-gate.diff')
CONTROLS = dict(cancel='STOP retry', consumed='late=6 retry=-5 stops=1 pins=1 refs=1 contexts=1',
                contract='27 admission refusals', irq='pending HWSP, late replay passed',
                poststop='72 refusals', private='38 register refusals', words='6144 corrupt words rejected')


def gate(clean, extra=()):
    with tempfile.TemporaryDirectory() as work:
        temp = Path(work)
        copy_gate(clean, temp)
        git(temp, 'init', '-q')
        git(temp, 'add', '-f', '.')
        for path in PATCHES+extra:
            git(temp, 'apply', '--index', '--whitespace=error-all', ROOT/path)
        tree = git(temp, 'write-tree')
        rows = {name: rv.file_digest(temp/name) for name in git(temp, 'ls-files').splitlines()}
    rows[HEADER] = rv.file_digest(clean/HEADER)
    require(len(rows) == 20 and rows[HEADER] ==
            '71887bf369eb7e25cc7630eaf7392da54e1a328cab7390753dbccdea6ba91a8b', 'Gate header')
    return tree, rows


def subset(rows, name):
    return {f.split('/', 1)[1]: h for f, h in rows.items() if f.startswith(name + '/')}


def ddi(rows):
    # The Linux manifest contains digests but no mode or file body. Recreate
    # the canonical TL04 receipt using regular non-executable files only.
    text = ''.join(f'100644 {rows[f]}  {f}\n' for f in sorted(rows, key=Path))
    require(len(rows) == 164 and rv.sha(text.encode()) == tl04_ddi.EXPORT, 'DDI receipt')
    return text


def check_nm(profile, mode, text):
    pairs = [tuple(row.split()[-2:]) for row in text.splitlines() if row.strip()]
    require(pairs and all(len(row) == 2 for row in pairs), 'nm ' + mode)
    if mode == 'linuxkpi':
        require(('U', 'memcmp') not in pairs and
                (profile == 'stock' or ('U', 'bcmp') in pairs), 'LinuxKPI comparator')
    expected = {
        'linuxkpi': [('T', 'lkpi_npe_' + s) for s in
                     ('probe_check3', 'probe_owner', 'snapshot_v1', 'receipt_v1')],
        'headless': [('T', 'i915n_check3_reserve'), ('T', 'i915n_check3_cancel'),
                     ('U', 'lkpi_npe_probe_owner'), ('U', 'lkpi_npe_snapshot_v1')],
        'display': [('T', 'i915n_check3_reserve'), ('T', 'i915n_check3_cancel')]}
    names = {name for items in expected.values() for _, name in items}
    actual = [pair for pair in pairs if pair[1] in names]
    wanted = expected.get(mode, []) if profile == 'paired' else []
    require(sorted(actual) == sorted(wanted), 'private symbols ' + profile + ' ' + mode)


def groups(read, profile, source):
    prefix = profile + '-' + source.name
    objects = rv.checksums(read(prefix + '/objects.sha256'))
    log = read(prefix + '.log').decode().splitlines()
    require(log[0] == f'{profile} {source.name} {len(objects)} ELF and depfile pairs', prefix)
    paths = []
    for i, (mode, sources) in enumerate(matrix.inventory(source).items(), 1):
        order = [str(Path(mode) / p.relative_to(source/'usr/src').with_suffix('.o')) for p in sources]
        paths += order
        require(re.fullmatch(rf'{mode} {len(order)} [0-9a-f]{{64}}', log[i]), mode + ' count')
        base = prefix + '/' + mode
        loads = re.findall(r'^LOAD (.+)$', read(base+'.map').decode(), re.M)
        require(len(loads) == len(order) and all(f.endswith('/'+prefix+'/'+path)
                for f, path in zip(loads, order)), base + ' LOAD sequence')
        check_nm(profile, mode, read(base+'.nm').decode())
    require(paths == list(objects), prefix + ' object sequence')
    modes = ['linuxkpi', 'drm_helpers', 'drm_kms', 'headless', 'display']
    require(len(log) == 13 and all(line.startswith(profile+' '+mode+' ') and
            line.endswith('ELF negative controls passed') for line, mode in zip(log[8:], modes)), prefix)
    print(prefix, len(paths), 'object records, 7 LOAD sequences and 7 nm reports')
    return objects


def review(number, artifacts, stage, overlay):
    run, artifact, head, digest = PINS[number]
    directory = artifacts/str(run)
    meta, = rv.obj((directory/'artifacts.json').read_bytes())['artifacts']
    wf = meta['workflow_run']
    z = directory/(str(artifact)+'.zip')
    require(wf['id'] == run and wf['head_sha'] == head and wf['head_branch'] == rv.BRANCH and
            wf['repository_id'] == wf['head_repository_id'] == rv.REPO_ID and
            meta['name'] == f'TL11-Linux-{run}-1' and meta['id'] == artifact and
            meta['digest'] == 'sha256:'+digest and z.stat().st_size == meta['size_in_bytes']
            and rv.file_digest(z) == digest, 'artifact identity')
    print(number, run, artifact, digest)
    parent = git(ROOT, 'rev-parse', head+'^')
    request = rv.TL + '/linux/request.txt'
    require(git(ROOT, 'diff', '--name-only', parent, head, '--', ':/') == request and
            git(ROOT, 'show', head+':'+request) == parent, 'non-isolated request')
    print('trigger', head, 'source', parent)
    trees = {k: v for k, _, v in (line.split() for line in
             git(ROOT, 'show', head+':'+rv.TL+'/trees.txt').splitlines())}
    with zipfile.ZipFile(z) as archive:
        remaining = rv.inventory(archive)

        def read(name):
            remaining.remove(name)
            return rv.read(archive, name)

        require(read('input').decode().splitlines() == [head, parent] and read('gcc'), 'input')
        inputs = rv.checksums(read('inputs.sha256'))
        profile = read('profile.json')
        info = rv.obj(profile)
        require(len(inputs) == (3380 if number >= 22 else 3376) and inputs['profile.json'] == rv.sha(profile) and
                info['inputs'] == trees and info['gate_files_checked'] is True and
                info['native_executed'] is False and info['profile'] == 'stock' and
                info['pin'] == rv.GATE and trees['ddi'] == tl04_ddi.NEW_TREE, 'profile')
        require(overlay == (trees['gate'], subset(inputs, 'gate')), 'Gate overlay')
        receipt = ddi(subset(inputs, 'ddi'))
        stage_log = read('stage.log').decode().splitlines()
        require(rv.obj(stage_log[-2].encode()) == info and any(
                line.endswith('sources and modes verified '+tl04_ddi.EXPORT)
                for line in stage_log), 'runner staging')
        objects = {}
        for label in rv.LABELS:
            source = stage/label
            tree, count, text = measure_export(source)
            require(tree == trees[label] and text == read(label+'.sha256') and
                    rv.checksums(text) == subset(inputs, label), label + ' staged bytes and modes')
            controls = dict(CONTROLS, halt='67 refusals' if number == 20 else '88 refusals and 6 changed retries')
            for key, token in controls.items():
                require(token in read(label+'-'+key+'.log').decode(), label+' '+key)
            print(label, tree, count, 'files, 8 control logs, GT', controls['halt'])
            for mode in rv.PROFILES:
                objects[mode, label] = groups(read, mode, source)
        require(not remaining, 'unexpected archive entries')
    return inputs, receipt, objects


def main(artifacts, clean, before, after, final=None, classified=None, reserved=None):
    overlay = gate(clean)
    a, d1, old = review(20, artifacts, before, overlay)
    b, d2, new = review(21, artifacts, after, overlay)
    require(d1 == d2, 'DDI changed')
    print('Per run: 3191 local A0/A1 files, 20 local Gate files, profile.json, 164 DDI receipts')
    print('DDI manifest only, regular 100644:', tl04_ddi.EXPORT)
    changed = {p for p in a.keys() | b.keys() if a.get(p) != b.get(p)}
    require(changed == {'profile.json'} | {
        label+'/usr/src/contrib/linux/drivers/gpu/drm/i915/'+f for label in rv.LABELS
        for f in ('gem/i915_gem_execbuffer.c', 'i915n_check3.inc', 'i915n_check3.h')}, 'source delta')
    for key in old:
        require(old[key].keys() == new[key].keys(), 'object paths changed')
        delta = [p for p, h in old[key].items() if h != new[key][p]]
        require(all(p.startswith(('headless/', 'display/')) for p in delta)
                and sum(p.endswith('/i915_gem_execbuffer.o') for p in delta) == 2, 'object delta')
        print(*key, 'changed object records', len(delta))
    if final:
        c, d3, last = review(22, artifacts, final, gate(clean, ('tl13/platform/bar-gate.diff',)))
        require(d2 == d3, 'DDI changed')
        changed = {p for p in b.keys() | c.keys() if b.get(p) != c.get(p)}
        require(changed == {'profile.json', 'gate/usr/src/uts/common/sys/ddi_impldefs.h',
            'gate/usr/src/uts/i86pc/io/immu_dvma.c'} | {
            label+'/usr/src/contrib/linux/drivers/gpu/drm/i915/'+f for label in rv.LABELS
            for f in ('i915n_guard.inc','i915n_iris.inc','i915n_iris_ref.inc')}, 'source delta 22')
        for key in new:
            require(new[key].keys() == last[key].keys(), 'object paths changed')
            delta = [p for p,h in new[key].items() if h!=last[key][p]]
            print(*key, 'changed object records in 22',len(delta))
            if key[0]=='paired':
                require(len(delta) == 1 and delta[0].startswith('headless/') and
                        delta[0].endswith('/i915_gem_execbuffer.o'), 'paired Iris headless')
            else:
                require(not delta, 'stock must be unchanged')
    if classified:
        overlay23 = gate(clean, ('tl13/platform/bar-gate.diff',))
        d, d4, current = review(23, artifacts, classified, overlay23)
        require(d3 == d4, 'DDI changed in 23')
        paths = lambda files: {'profile.json'} | {
            label+'/usr/src/contrib/linux/drivers/gpu/drm/i915/'+f
            for label in rv.LABELS for f in files}
        changed = {p for p in d.keys() | c.keys() if d.get(p) != c.get(p)}
        require(changed == paths(('i915_irq.c','intel_device_info.c',
                                   'i915n_check3.h','i915n_check3.inc')), 'source delta 23')
        for key in last:
            require(last[key].keys() == current[key].keys(), 'object paths changed in 23')
            delta = [p for p,h in last[key].items() if h!=current[key][p]]
            if key[0] == 'stock':
                require(not delta, 'stock modified in 23')
            else:
                require(len(delta) == 232 and all(p.startswith(('headless/', 'display/'))
                        for p in delta) and all(sum(p.endswith('/'+name+'.o') for p in delta)==2
                        for name in ('i915_driver','i915_irq','intel_device_info')), 'paired delta 23')
            print(*key, 'changed object records in 23',len(delta))
    if reserved:
        e, d5, locked = review(24, artifacts, reserved, overlay23)
        require(d4 == d5, 'DDI changed in 24')
        changed = {p for p in d.keys() | e.keys() if d.get(p) != e.get(p)}
        require(changed == paths(('gem/i915_gem_stolen.c',)), 'source delta 24')
        for key in current:
            require(current[key].keys() == locked[key].keys(), 'object paths changed in 24')
            delta = [p for p,h in current[key].items() if h!=locked[key][p]]
            if key[0] == 'stock':
                require(not delta, 'stock modified in 24')
            else:
                require(len(delta) == 1 and delta[0].startswith('headless/') and
                        delta[0].endswith('/i915_gem_stolen.o'), 'paired delta 24')
            print(*key, 'changed object records in 24',len(delta))
    print('Host evidence only. Object bodies unavailable. No native or hardware claim.')


if __name__ == '__main__':
    if len(sys.argv) not in (5,6,7,8):
        raise SystemExit('usage: review_host.py ARTIFACTS CLEAN_C893 STAGED20 STAGED21 [STAGED22 [STAGED23 [STAGED24]]]')
    main(*(Path(x).resolve() for x in sys.argv[1:]))
