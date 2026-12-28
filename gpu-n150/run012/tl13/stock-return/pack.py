# SPDX-License-Identifier: MIT
"""Build a reproducible ZIP. The target must be new and outside the source."""
from pathlib import Path
import hashlib
import sys
import zipfile

here = Path(__file__).resolve().parent
legacy = here.parents[1]/'tl11/recovery/preflight'
out = Path(sys.argv[1]).resolve()
if out.name != 'OI-N150-STOCK-RETURN-RU.zip' or here in out.parents:
    raise ValueError('destination')
files = {}
for root, names in [(here, ('__main__.py','stock.py','00-START-RU.md')),
                    (legacy, ('check1a.py','probe.py'))]:
    for name in names:
        p = root/name
        if p.is_symlink() or p.resolve().parent != root or not p.is_file():
            raise ValueError('source')
        files[name] = p.read_bytes()
files['SHA256SUMS.txt'] = ''.join(
    hashlib.sha256(files[n]).hexdigest()+'  '+n+'\n' for n in sorted(files)
).encode('ascii')
with zipfile.ZipFile(out, 'x') as z:
    for name, data in sorted(files.items()):
        member = zipfile.ZipInfo(name, (2026,12,28,0,0,0))
        member.create_system = 3
        member.external_attr = 0o100644 << 16
        z.writestr(member, data, zipfile.ZIP_STORED)
print(hashlib.sha256(out.read_bytes()).hexdigest(), out.name)
