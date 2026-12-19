from pathlib import Path
import zipfile,sys
source=Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'w') as z:
    for p in sorted(source.rglob('*')):
        assert not p.is_symlink()
        if p.is_file():
            info=zipfile.ZipInfo(p.relative_to(source).as_posix(),(2026,12,19,0,0,0))
            info.create_system=3
            info.external_attr=(0o100755 if p.stat().st_mode&0o111 else 0o100644)<<16
            z.writestr(info,p.read_bytes(),zipfile.ZIP_DEFLATED,compresslevel=7)
