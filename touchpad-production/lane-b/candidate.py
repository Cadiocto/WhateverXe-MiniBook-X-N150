"""Lane B host-only replay / read-only guest checks. Never launches a build."""
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
P = HERE.parent
PATCHES = P / 'patches'
NAME = 'SHA256SUMS-PATCH-SERIES-0001-0036.txt'
SHA = '6549f6de1a66ae296c6d5a64790fcb08a75226b3eaa2e50f824e190d145fd064'
BASE = '80d97c9cc5406e0111f15a1063afc709423e64ab64b7f11a43ce66342603aaf7'
PIN = 'c893fd03ad8b8be59f62b9f3a1573835ff5b1b67'
TREE = '9d4100ed5e07833d4ccabb21341749c11dbfb6ee'


def require(ok, message):
    if not ok:
        raise SystemExit('FAIL ' + message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def series():
    spec = importlib.util.spec_from_file_location('lane_b_series', P/'build/apply-patch-series.py')
    helper = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = helper
    spec.loader.exec_module(helper)
    old = PATCHES/helper.MANIFEST_NAME
    manifest = PATCHES/NAME
    require(digest(old) == BASE and digest(manifest) == SHA, 'pinned manifest')
    require(manifest.read_bytes().startswith(old.read_bytes()), 'P31 prefix')
    prev = PATCHES/NAME.replace('0036','0032')
    require(digest(prev) == '69e3f9264e7762f12ff64b85d8ddbd6840a63bb0e3cdc75e78aa5a01d889c387'
            and manifest.read_bytes().startswith(prev.read_bytes()), 'P32 prefix')
    helper.MANIFEST_NAME = NAME
    helper.REQUIRED_SERIES_COUNT = 36
    return helper, helper.load_series(P)


def identity(target):
    value = subprocess.check_output(['git','-C',str(target),'rev-parse','HEAD','HEAD^{tree}'],text=True)
    require(value.splitlines() == [PIN,TREE], 'kernel base')


def inventory(target):
    rows = (HERE/'result.sha256').read_text().splitlines()
    require(len(rows) == 52 and len(set(rows)) == 52, 'inventory')
    for row in rows:
        h, name = row.split()
        path = target/name
        require(not path.is_symlink() and digest(path) == h, name)


def files(target):
    identity(target)
    inventory(target)
    subprocess.run(['git','-C',str(target),'diff','--check'],check=True)
    print('EXACT_OUTPUT_52=PASS')


def main():
    mode, root, logfile = sys.argv[1:]
    target = Path(root).resolve()
    log = Path(logfile).resolve()
    identity(target)
    helper, records = series()
    expected = [f'PASS {r.number:04d}/{r.origin}/{r.filename}' for r in records]
    if mode == 'replay':
        helper.replay(target,P,log)
    elif mode == 'extend':
        # Reuse only the immediately preceding clean P31 preflight.
        original = log.with_name(log.name.replace('0036','0031')).read_text()
        require([l for l in original.splitlines() if l.startswith('PASS ')] == expected[:31]
                and original.endswith('PATCH_SERIES_REPLAY=PASS\n'), 'P31 log')
        for line in (HERE/'p31.sha256').read_text().splitlines():
            h, name = line.split()
            require(digest(target/name)==h, 'P31 '+name)
        with log.open('w') as stream:
            stream.write('PATCH_SERIES_COUNT=36\n'+'\n'.join(expected[:31])+'\n')
            for r in records[31:]:
                for flags in (['--check'],[]):
                    helper.run(['git','apply',*flags,str(r.path)],target,stream,'APPLY',r)
                helper.run(['git','diff','--check'],target,stream,'DIFF',r)
                stream.write(expected[r.number-1]+'\n')
            files(target)
            stream.write('PATCH_SERIES_REPLAY=PASS\n')
    else:
        require(mode == 'verify','unknown command')
    lines = log.read_text().splitlines()
    require([l for l in lines if l.startswith('PASS ')] == expected and
            lines[-1]=='PATCH_SERIES_REPLAY=PASS' and 'PATCH_SERIES_COUNT=36' in lines,
            'exact replay order')
    files(target)
    print('LANE_B_P36=PASS',SHA)


if __name__ == '__main__':
    main()
