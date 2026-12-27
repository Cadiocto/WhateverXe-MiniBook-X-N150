"""Run native DRM symbol checks on Linux partial links, without loading code."""
import argparse
from pathlib import Path
import subprocess as sp
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ci'))
from host_console import profile


def test(link, other, name, path, tmp):
    table = link.symbols(path)
    exports, imports = link.drm_abi(name, table)
    checks = 0

    def reject(edited):
        nonlocal checks
        try:
            link.drm_abi(name, edited)
        except ValueError:
            checks += 1
            return
        raise RuntimeError('invalid binding accepted in '+name)

    # Work on the actual readelf rows and keep the original artifact intact.
    for sym in sorted(exports | imports):
        reject({k: v for k, v in table.items() if k != sym})
        row, = table[sym]
        for field, value in ((2, 'OBJECT'), (3, 'WEAK'), (4, 'HIDDEN')):
            changed = row[:field] + (value,) + row[field+1:]
            reject({**table, sym: {changed}})
    reject({**table, 'lkpi_npe_unexpected': {('0', '0', 'NOTYPE', 'GLOBAL', 'DEFAULT', 'UND')}})
    register = 'drm_illumos_npe_register'
    if register not in exports:
        reject({**table, register: {('0', '8', 'FUNC', 'GLOBAL', 'DEFAULT', '1')}})
    mutations = checks
    if name not in ('drm_helpers', 'drm_kms'):
        try:
            other.drm_abi(name, table)
        except ValueError:
            checks += 1
        else:
            raise RuntimeError('wrong profile accepted in '+name)
    # Exercise readelf on altered copies too. A HIDDEN definition still has
    # type T in nm -g, so validating the nm letter alone is insufficient.
    changed = tmp/'changed.o'
    if name == 'drm_helpers':
        sp.run(['objcopy', '--add-symbol', register+'=.text:0,global,function',
                path, changed], check=True)
        reject(link.symbols(changed))
    if name == 'drm_core':
        sp.run(['objcopy', '--weaken-symbol', register, path, changed], check=True)
        reject(link.symbols(changed))
        hidden = tmp/'hidden.o'
        sp.run(['as', '--64', '-o', hidden], check=True, text=True,
               input='.hidden '+register+'\n.section .note.GNU-stack,"",@progbits\n')
        sp.run(['ld', '-r', '-o', changed, hidden, path], check=True)
        reject(link.symbols(changed))
    print(link.PROFILE, name, len(exports), 'exports,', len(imports), 'imports,',
          mutations, 'row and', checks-mutations, 'ELF negative controls passed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=('stock', 'paired'))
    parser.add_argument('--objects', type=Path, help='Linux matrix output for one label')
    parser.add_argument('--rust', type=Path, help='libdrm_module.a for this label and profile')
    args = parser.parse_args()
    if not (args.objects or args.rust):
        parser.error('specify --objects or --rust')
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        link = profile(tmp, args.profile)
        other = profile(tmp, 'stock' if args.profile == 'paired' else 'paired')
        if args.objects:
            for name in ('linuxkpi', 'drm_helpers', 'drm_kms', 'headless', 'display'):
                test(link, other, name, args.objects/(name+'.host.o'), tmp)
        if args.rust:
            # Keep Rust separate from LinuxKPI so ld cannot hide ABI mistakes.
            obj = tmp/'drm_core.o'
            sp.run(['ld', '-r', '-o', obj, '--whole-archive', args.rust,
                    '--no-whole-archive'], check=True)
            test(link, other, 'drm_core', obj, tmp)


if __name__ == '__main__':
    main()
