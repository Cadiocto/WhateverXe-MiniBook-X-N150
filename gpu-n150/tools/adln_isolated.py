#!/usr/bin/env python3
"""Offline inventory + Linux host ELF. Never call build.sh or a kernel."""
import argparse
import difflib
import hashlib
from pathlib import Path
import subprocess
import runpy
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ELF = runpy.run_path(str(ROOT / 'tools/adln_a1_elf.py'))
I915 = 'usr/src/uts/intel/io/i915n/'
PINS = {
    I915 + 'tus.txt': '8fb0ca560dde669adfcb74fcdb2adf6d078bd053',
    I915 + 'display-tus.txt': '2b4f8d2fc20c4a7fccd1265986374dd1ee8a9628',
    'usr/src/uts/intel/Makefile.files': '10a300ec1ddc66cd484f3140393e39cfbe93609d',
    'usr/src/uts/intel/i915n/Makefile': '198f9a9da1ddd9033524aff6165fc68417a83b71',
    'usr/src/uts/Makefile.targ': '60d5dd0c05eed5bfd9f4efd30d510fafbf9a0acc',
    'usr/src/tools/build/gates.sh': '1d4fe1595adc1f4ad12111de80891721f30e01b7',
    I915 + 'flags.sh': 'e0eb97cab9992fed3d72784b82a0d19d49bf8742',
    I915 + 'build.sh': '7c6fd6471e5b235f1ac84691d522775797c2d735',
    'usr/src/tools/build/tus.sh': '9226e5a62a30fb650ff9ccf01275b3e8acb2001b',
    'usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c': '4db7e88cb24f92705c2c4cf1809e7347c1b350c4',
}
UNITS = {
    'amd64_pa': 'amd64_pa_limit',
    'bar_inventory': 'amd64_fb_preflight',
    'framebuffer_preserve': 'fb_prepare',
    'illumos_pci_config_adapter': 'illumos_pci_decode_stolen',
    'pci_ranges': 'pci_nexus_compose',
    'pci_resources': 'oi_npe_resources',
    'stolen_memory': 'stolen_decode',
}
SOURCES = ['illumos/adln_' + name + '.c' for name in UNITS]
SYMS = {'adln_' + s for s in UNITS.values()}


def require(ok, msg):
    if not ok:
        raise SystemExit('FAIL ' + str(msg))


def run(*cmd, **params):
    return subprocess.run(cmd, check=True, stdout=subprocess.PIPE,
                          text=True, **params).stdout


def pinned(repo):
    data = {}
    for rel, sha in PINS.items():
        raw = (repo / rel).read_bytes()
        oid = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
        require(oid == sha, 'unexpected blob ' + rel)
        data[rel] = raw
    print('illumos-drm f65a9df3079f57a8479cd1d966bcd400e5def710, 10 pinned blobs verified')
    return data


def inventory(data, tmp, repo, memory):
    # Reuse only the audited list expansion (76..88). Never run the build.
    body = b''.join(data[I915 + 'build.sh'].splitlines(True)[75:88])
    tus = tmp / 'candidate.tus'
    tus.write_bytes(data[I915 + 'tus.txt'].rstrip(b'\n') + b'\n' +
                    ''.join(s + '\n' for s in SOURCES).encode())
    for key in ('tus.txt', 'display-tus.txt'):
        path = tmp / I915 / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data[I915 + key])
    # dmake reads the fixed path through tus.sh. TUS= only affects build.sh.
    # Prove the optional one-list overlay inside tmp, leaving repo untouched.
    rel = I915 + 'tus.txt'
    delta = ''.join(difflib.unified_diff(
        data[rel].decode().splitlines(True), tus.read_text().splitlines(True),
        fromfile='a/' + rel, tofile='b/' + rel))
    overlay = tmp / 'A1-inventory.diff'
    overlay.write_text(delta)
    for disp, n, label in [('0', 158, 'headless'), ('1', 292, 'display')]:
        env = dict(PATH='/usr/bin:/bin', LC_ALL='C', CODEMGR_WS=str(tmp),
                   I915_DISPLAY=disp, DISPLAY_TUS=str(tmp / I915 / 'display-tus.txt'))
        standard = run('/bin/sh', '-c', data['usr/src/tools/build/tus.sh'].decode(),
                       'tus.sh', 'i915', env=env).splitlines()
        require(len(standard) == n and not set(standard).intersection(SOURCES), label)
        for tag, src in [('base', tmp / I915 / 'tus.txt'), ('plan', tus)]:
            out = tmp / (label + '-' + tag)
            out.mkdir()
            run('/bin/sh', '-ec', body.decode(), env=dict(env, OUT=str(out), TUS=str(src)))
            selected = (out / 'tus.txt').read_text().splitlines()
            expected = standard + ([] if tag == 'base' else SOURCES)
            require(sorted(selected) == sorted(expected), 'inventory drift ' + label)
            require([s for s in selected if s not in SOURCES] == standard, 'order')
            if tag == 'plan':
                (tmp / (label + '.expected')).write_bytes((out / 'tus.txt').read_bytes())
        run('git', 'apply', '--check', overlay, cwd=tmp)
        run('git', 'apply', overlay, cwd=tmp)
        require((tmp / rel).read_bytes() == tus.read_bytes(), 'wrong overlay')
        for_tus = run('/bin/sh', '-c', data['usr/src/tools/build/tus.sh'].decode(),
                      'tus.sh', 'i915', env=env).splitlines()
        require(for_tus == selected, 'dmake/build.sh inventory divergence ' + label)
        obj = sorted('obj/' + t[:-2] + '.o' for t in for_tus)
        require(len(set(obj)) == len(obj), 'duplicate object')
        for tu in for_tus:
            if tu in SOURCES:
                src = memory / Path(tu).name
            elif tu.startswith('illumos/'):
                src = repo / I915 / tu
            else:
                src = repo / 'usr/src/contrib/linux/drivers/gpu/drm/i915' / tu
            require(src.is_file() and not src.is_symlink(), 'missing TU ' + tu)
            if tu not in SOURCES:
                require(b'adln_' not in src.read_bytes().replace(b'adlp_adln_ids', b''),
                        'inspect possible direct reference ' + tu)
        (tmp / (label + '.objects')).write_text(''.join(x + '\n' for x in obj))
        run('git', 'apply', '--reverse', '--check', overlay, cwd=tmp)
        run('git', 'apply', '--reverse', overlay, cwd=tmp)
        require((tmp / rel).read_bytes() == data[rel], 'inventory not restored')
        print(label, 'dmake input matches build.sh, TU paths exist, no literal direct caller, reverse OK')
        print(label, 'stock=%d direct=0/7 isolated-plan=%d direct=7/7' % (n, n + 7))
    for label, digest in ELF['PLAN'].items():
        require(ELF['sha'](tmp / (label + '.objects')) == digest, 'wrong plan ' + label)
    print('Plan only. No native compiler, object, ELF, probe or module load.')


def defined(obj):
    return {row.split()[0] for row in run('nm', '-g', '--defined-only', '-P', obj)
            .splitlines() if row.startswith('adln_')}


def host(tmp, memory, sanitize):
    mode = 'ubsan' if sanitize else 'gcc'
    dst = tmp / mode
    dst.mkdir()
    flags = ['-std=c99', '-Wall', '-Wextra', '-Werror', '-pedantic', '-fno-strict-aliasing',
             '-ffunction-sections', '-fdata-sections', '-I', ROOT / 'tests/fixtures/adln-lkpi',
             '-I', memory, '-I', tmp]
    flags += (['-O1', '-fsanitize=undefined', '-fno-sanitize-recover=all']
              if sanitize else ['-O2'])
    obj, exports = [], set()
    expected = ELF['expected']()
    for key, symbol in UNITS.items():
        src = memory / ('adln_' + key + '.c')
        o = dst / (src.stem + '.o')
        run('gcc', *flags, '-Dcurrent=lkpi_current()', '-c', src, '-o', o)
        defs = defined(o)
        ELF['check_defs'](ELF['symbols'](o), expected['obj/illumos/' + o.name])
        require('adln_' + symbol in defs and not (defs & exports), o.name)
        exports |= defs
        obj.append(o)
        print(mode, src.name, '->', o.name, '-> adln_' + symbol)
    # A missing consumer-independent TU must be detected even when ld -r accepts it.
    partial = dst / 'incomplete.o'
    run('gcc', '-r', *(o for o in obj if o.stem != 'adln_pci_resources'), '-o', partial)
    require(SYMS - defined(partial) == {'adln_oi_npe_resources'}, 'negative control')
    full = dst / 'adln.o'
    run('gcc', '-r', *obj, '-o', full)
    require(defined(full) == exports and SYMS <= exports, 'relocatable symbol mismatch')
    ELF['check_defs'](ELF['symbols'](full), set().union(*expected.values()))
    print(mode, 'ELF symbols verified against every header and individual object')
    undef = run('nm', '-u', full).splitlines()
    require(not any(row.split()[-1].startswith('adln_') for row in undef), 'unresolved')
    print(mode, 'ELF ET_REL linked 7/7, exports=%d, missing-TU control detected' % len(exports))
    print('host imports except sanitizer:', ' '.join(sorted(row.split()[-1] for row in undef
                                                        if '__ubsan' not in row)))
    retained = set()
    tests = ['adln_' + s + '_test' for s in UNITS if s != 'bar_inventory']
    for name in tests + ['adln_oi_npe_test', 'adln_lkpi_bar_replay']:
        exe = dst / name
        run('gcc', *flags, ROOT / 'tests' / (name + '.c'), full,
            '-Wl,--gc-sections', '-o', exe)
        retained |= defined(exe)
        result = run(exe)
        print(mode, name, 'exit=0')
        print(result.strip())
    require(SYMS <= retained, 'never retained in any host executable: ' + str(SYMS - retained))
    print(mode, '7/7 representative exports retained across host programs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('drm', type=Path, help='pinned illumos-drm source root')
    parser.add_argument('--memory', type=Path, default=ROOT / 'memory',
                        help='optional post-0007 illumos directory, checked against mirrors')
    parser.add_argument('--plan-dir', type=Path, help='new directory for inventory files only')
    args = parser.parse_args()
    data = pinned(args.drm)
    for name in SOURCES:
        for ext in ('.c', '.h'):
            leaf = Path(name).with_suffix(ext).name
            require((args.memory / leaf).read_bytes() == (ROOT / 'memory' / leaf).read_bytes(),
                    'mirror mismatch ' + leaf)
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        inventory(data, tmp, args.drm, args.memory)
        raw = data['usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c']
        (tmp / 'pinned-bars.inc').write_bytes(b''.join(raw.splitlines(True)[847:923]))
        print('lkpi_pci.c:848-923 unmodified bodies, mock DDI on 2026-12-17 cells')
        print(run('gcc', '--version').splitlines()[0])
        for sanitize in [False, True]:
            host(tmp, args.memory, sanitize)
        if args.plan_dir:
            args.plan_dir.mkdir()
            for item in ('candidate.tus', 'headless.expected', 'display.expected',
                         'A1-inventory.diff', 'headless.objects', 'display.objects'):
                (args.plan_dir / item).write_bytes((tmp / item).read_bytes())
    print('PASS host only. Target ABI, runtime and hardware unverified.')


if __name__ == '__main__':
    main()
