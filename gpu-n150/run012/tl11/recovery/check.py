"""Build the c893 host replay from pinned Gate source only. No pool access."""
import hashlib
from pathlib import Path
import subprocess as sp
import sys
import tarfile
import tempfile

here = Path(__file__).resolve().parent
old = here.parents[1] / 'tl10/recovery'
gate = Path(sys.argv[1]).resolve(strict=True)
pin = 'c893fd03ad8b8be59f62b9f3a1573835ff5b1b67'
head = sp.check_output(['git', 'rev-parse', 'HEAD'], cwd=gate, text=True).strip()
if head != pin:
    raise SystemExit('unexpected gate')
with tempfile.TemporaryDirectory() as name:
    temp = Path(name)
    source = temp / 'pinned.tar.xz'
    manifest = (old / 'sources.sha1').read_text()
    with tarfile.open(source, 'w:xz') as out:
        for line in manifest.splitlines():
            sha, rel = line.split()
            p = gate / rel
            if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(gate):
                raise SystemExit('not pinned file: ' + rel)
            data = p.read_bytes()
            if hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest() != sha:
                raise SystemExit('wrong source: ' + rel)
            out.add(p, arcname=rel, recursive=False)
    sp.run(['bash', old / 'check.sh', source], check=True)
    (temp / 'sources.sha1').write_text(manifest)
    (temp / 'check.py').write_bytes((old / 'check.py').read_bytes())
    original = (old / 'loader.c').read_text()
    site = '    puts("HOST ONLY.'
    if original.count(site) != 1:
        raise SystemExit('harness layout')
    (temp / 'loader.c').write_text(original.replace(site, (here / 'restart.inc').read_text() + site))
    # Restrict the large stdout transcript. Compiler and sanitizer diagnostics
    # stay on stderr. A nonzero child exit is always fatal.
    log = temp / 'transcript'
    with log.open('wb') as f:
        sp.run([sys.executable, '-IB', temp / 'check.py', source], stdout=f, check=True)
    rows = [line for line in log.read_text().splitlines() if line.startswith('c893 RAM: ')]
    if len(rows) != 1:
        raise SystemExit('missing replay result')
    print(rows[0])
