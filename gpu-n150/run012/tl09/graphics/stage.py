"""Private userspace overlay on TL09 input. Never touch the historical checkout."""
import hashlib
from pathlib import Path
import subprocess as sp
import shutil
import sys

here = Path(__file__).resolve().parent
repo, out = (Path(arg).resolve() for arg in sys.argv[1:])
assert __debug__ and not out.exists() and not out.is_relative_to(repo)
def verify(folder, manifest):
    for line in (here / manifest).read_text().splitlines():
        sha, name = line.split('  ')
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == sha, name
verify(repo, 'before.sha256')
shutil.copytree(repo / 'gpu-n150', out / 'gpu-n150',
                ignore=shutil.ignore_patterns('tl09', '__pycache__', '.git'))
patch = ['git','apply','--no-index','--whitespace=error-all']
for options in (['--check'], [], ['-R'], []):
    sp.run([*patch, *options, here / 'graphics.diff'], cwd=out, check=True)
    verify(out, 'before.sha256' if options else 'after.sha256')
print('TL09 userspace patch forward and reverse, pinned preimages and outputs PASS')
