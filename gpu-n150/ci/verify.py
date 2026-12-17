"""Verify GNU-style SHA256 lists with stock OpenIndiana Python."""
import hashlib
from pathlib import Path
import sys


def verify(filename):
    seen=set()
    for line in Path(filename).read_text().splitlines():
        want,name=line.split('  ',1)
        p=Path(name)
        if p.is_absolute() or '..' in p.parts or name in seen:
            raise ValueError('Unsafe or duplicate input '+name)
        h=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda: f.read(1024*1024),b''):
                h.update(chunk)
        if h.hexdigest()!=want:
            raise ValueError('SHA-256 mismatch '+name)
        seen.add(name)
        print(name+': OK')
    if not seen:
        raise ValueError('Empty manifest')


if __name__=='__main__':
    verify(sys.argv[1])
