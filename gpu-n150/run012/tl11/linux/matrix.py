"""Generate and partially link actual C objects. This is not a native OI link."""
import concurrent.futures
import hashlib
from pathlib import Path
import subprocess as sp
import sys

here = Path(__file__).resolve().parent


def read(path):
    return [s.strip() for s in path.read_text().splitlines() if s.strip() and not s.startswith('#')]


def inventory(tree):
    src = tree / 'usr/src'
    drivers = src / 'uts/common/io'
    kpi, helpers, kms = (drivers / s for s in ('linuxkpi', 'drm_helpers', 'drm_kms'))
    linux = src / 'contrib/linux'
    drm = linux / 'drivers/gpu/drm'
    port = src / 'uts/intel/io/i915n'
    groups = {
        'linuxkpi': sorted((kpi / 'src').glob('*.c')),
        'linuxkpi_selftest': sorted((kpi / 'selftest').glob('*.c')),
        'drm_helpers': [helpers / 'drm_helpers/drm_helpers_mod.c', drm / 'drm_mm.c', drm / 'drm_cache.c'],
        'drm_helpers_test': sorted((helpers / 'test').glob('*.c')) + sorted(helpers.glob('*/tests/*selftest.c')),
        'drm_kms': [linux / n for n in read(kms / 'tus.txt')] + sorted((kms / 'illumos').glob('*.c'))
    }
    names = read(port / 'tus.txt')
    for mode in ('headless', 'display'):
        if mode == 'display':
            for n in read(port / 'display-tus.txt'):
                if n.startswith('-'):
                    names.remove(n[1:])
                else:
                    names.append(n)
        groups[mode] = [port / n if n.startswith('illumos/') else drm / 'i915' / n for n in names]
    extra = 7 if tree.name == 'A1' else 0
    if [len(g) for g in groups.values()] != [41, 7, 3, 4, 41, 158+extra, 292+extra]:
        raise ValueError('incorrect module inventory')
    return groups


def build(tree, gate, profile, dest, chosen=()):
    src = tree / 'usr/src'
    dest.mkdir(parents=True)
    evidence = dest / 'evidence'
    evidence.mkdir()
    records = []
    objects = {}
    seen = set()
    for mode, sources in inventory(tree).items():
        for path in sources:
            if chosen and path.stem not in chosen:
                continue
            path = path.resolve(strict=True)
            out = dest / mode / path.relative_to(src).with_suffix('.o')
            if out in seen:
                raise ValueError('duplicate TU ' + str(path))
            seen.add(out)
            out.parent.mkdir(parents=True, exist_ok=True)
            records.append((mode, path, out))
            objects.setdefault(mode, []).append(out)
    if chosen and set(chosen) != {p.stem for _, p, _ in records}:
        raise ValueError('missing selected TU')

    def compile_one(record):
        mode, path, obj = record
        module = 'i915' if mode in ('headless', 'display') else mode
        p = sp.run(['bash', here / 'compile.sh', tree, gate, mode, path, obj, module, profile],
                   text=True, capture_output=True, timeout=180)
        if p.returncode:
            report = p.stdout + p.stderr
            errors = [line for line in report.splitlines() if 'error:' in line]
            print(mode, path, *errors[:12], report[-3000:], sep='\n', flush=True)
            raise RuntimeError('failed ' + str(path))
        data = obj.read_bytes()
        deps = Path(str(obj)+'.d').read_text().split(':', 1)[1].replace('\\\n', ' ').split()
        if not data.startswith(b'\x7fELF\x02\x01\x01') or deps[0] != str(path):
            raise ValueError('ELF or dependency mismatch: ' + str(path))
        return hashlib.sha256(data).hexdigest() + '  ' + str(obj.relative_to(dest))

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        hashes = list(pool.map(compile_one, records))
    (evidence / 'objects.sha256').write_text('\n'.join(hashes) + '\n')
    print(profile, tree.name, len(hashes), 'ELF and depfile pairs', flush=True)
    for mode, paths in objects.items():
        out = dest / (mode + '.host.o')
        sp.run(['ld', '-r', '-Map=' + str(evidence / (mode + '.map')), '-o', out, *paths], check=True)
        nm = sp.check_output(['nm', '-g', out], text=True)
        (evidence / (mode + '.nm')).write_text(nm)
        if mode == 'linuxkpi':
            # Linux host ld -r permits a libc memcmp import that is absent
            # from the pinned illumos kernel DDI. Check this module alone.
            imports = {s.split()[-1] for s in nm.splitlines() if s.split()[:1]==['U']}
            if 'memcmp' in imports or (profile=='paired' and 'bcmp' not in imports):
                raise ValueError('LinuxKPI comparison ABI (c893 ddi.mapfile)')
        if chosen and mode in ('headless', 'display', 'linuxkpi'):
            expected = ('lkpi_npe_dormant', 'lkpi_npe_accept', 'lkpi_npe_prepare', 'lkpi_npe_cancel',
                        'lkpi_npe_drain_command','lkpi_npe_data_alloc','lkpi_npe_data_discard','lkpi_npe_gem_current','lkpi_npe_gem_visit','lkpi_npe_gem_collect',
                        'lkpi_npe_bind','lkpi_npe_unbind','lkpi_npe_probe','lkpi_npe_probe_check3','lkpi_npe_probe_owner','lkpi_npe_submit','lkpi_npe_shutdown','lkpi_npe_quiesce','lkpi_npe_probe_epoch','lkpi_npe_unbinding','lkpi_npe_cutoff','lkpi_npe_remove_result','lkpi_npe_receipt_v1','lkpi_npe_snapshot_v1') \
                if mode == 'linuxkpi' else ('i915n_check3_reserve', 'i915n_check3_cancel')
            for name in expected:
                count = sum(line.endswith(' T ' + name) for line in nm.splitlines())
                if count != int(profile == 'paired'):
                    raise ValueError(mode + ' invalid count: ' + name)
        print(mode, len(paths), hashlib.sha256(out.read_bytes()).hexdigest(), flush=True)
    if not chosen:
        sp.run([sys.executable, '-IB', here / 'drm_abi.py', profile, '--objects', dest], check=True)


if __name__ == '__main__':
    profile = sys.argv[3]
    if profile not in ('stock', 'paired'):
        raise ValueError(profile)
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(),
          profile, Path(sys.argv[4]).absolute(), sys.argv[5:])
