"""Additional offline checks on the installer, outside the 356 test count.
Run from the root of a verified review kit as an ordinary Linux user.
"""
import ast
import hashlib
import io
import os
from pathlib import Path
import runpy
import tempfile
from zipfile import ZipFile

if os.getuid()==0 or not __debug__:
    raise SystemExit('non-root, no -O')
base='AX101-RUN217-Installer'
with ZipFile('AX101-RUN217-Complete-Release.zip') as release:
    payload=release.read('AX101-RUN217-RC4-TL42-Installer.zip')
    meta=release.read('BUILD.txt').decode()
    files=dict(line.split('=',1) for line in meta.splitlines() if '=' in line)
    command=release.read('INSTALL-RUN217-RC4-TL42.txt')
    assert hashlib.sha256(payload).hexdigest().encode() in command
with tempfile.TemporaryDirectory() as work:
    tmp=Path(work)
    with ZipFile(io.BytesIO(payload)) as z:
        z.extractall(tmp)
    pkg=tmp/base
    modules=list(pkg.rglob('*.py'))
    for src in modules:
        ast.parse(src.read_bytes(),feature_version=(3,9))
    print('PY39_GRAMMAR=PASS',len(modules))
    upgrade=runpy.run_path(str(pkg/'update.py'))['Upgrade'](tmp,tmp,pkg)
    upgrade.check_package()
    build=pkg/'BUILD.txt'
    original=(pkg/'iwx').read_bytes()
    def refresh():
        lines=[]
        for path in sorted(pkg.rglob('*')):
            if path.name!='SHA256SUMS' and path.is_file():
                lines.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.relative_to(pkg).as_posix()+'\n')
        (pkg/'SHA256SUMS').write_text(''.join(lines))
    for variant in ('commit','driver','run','revision','new-iwx'):
        value=files[variant]
        if variant=='new-iwx':
            data=original+b'.'
            (pkg/'iwx').write_bytes(data)
            changed=hashlib.sha256(data).hexdigest()
        else:
            changed='0'*len(value)
        build.write_text(meta.replace(variant+'='+value,variant+'='+changed))
        refresh()
        try:
            upgrade.check_package()
        except RuntimeError as err:
            assert str(err)=='wrong RC4 provenance',str(err)
        else:
            raise AssertionError(variant)
        print('REJECT_REHASHED=PASS',variant)
        build.write_text(meta)
        (pkg/'iwx').write_bytes(original)
        refresh()
        upgrade.check_package()
    print('RC4_INSTALLER_PROVENANCE=PASS')
