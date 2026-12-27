"""Build the read-only preflight archive in a new file outside this directory."""
from pathlib import Path
import hashlib
import zipfile
import sys

base = Path(__file__).resolve().parent
src = sorted(p for p in base.rglob('*') if p.is_file() and
             p.suffix in {'.py','.txt','.md','.json'} and
             p.name not in {'pack.py','SHA256SUMS.txt'})
data = {p.relative_to(base).as_posix():p.read_bytes() for p in src}
assert all(not p.is_symlink() and base in p.resolve().parents for p in src)
assert {'00-START-RU.md','01-RETURN-RU.md','02-READINESS-RU.md','03-EVIDENCE-RU.md',
        '__main__.py','probe.py','check1a.py','check3_result.py','RESULT-RU.md',
        'evidence/linux-review.json','evidence/cpu-result.txt'} <= data.keys()
data['SHA256SUMS.txt'] = ''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n'
                                 for k,v in data.items()).encode('ascii')
out = Path(sys.argv[1]).resolve()
assert out.name == 'OI-N150-FIRST-PREFLIGHT-RU.zip' and base not in out.parents
with zipfile.ZipFile(out, 'x') as z:
    for name,b in data.items():
        i = zipfile.ZipInfo(name, (2026,12,27,0,0,0))
        i.create_system = 3
        i.external_attr = 0o100644 << 16
        z.writestr(i,b,zipfile.ZIP_DEFLATED,compresslevel=9)
print(len(data)-1, out.stat().st_size, hashlib.sha256(out.read_bytes()).hexdigest())
