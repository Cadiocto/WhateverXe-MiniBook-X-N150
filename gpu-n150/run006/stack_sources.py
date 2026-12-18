"""Reproduce the source index using a directory of original pinned text files."""
from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent


def scan(directory):
    index = json.loads((HERE/'stack-pins.json').read_text())
    out = {}
    for key,pin in index.items():
        b = (directory/key).read_bytes()
        oid = hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        if oid!=pin['blob']:
            raise ValueError('Git blob '+key)
        lines = b.decode('utf-8').splitlines()
        hits = [[i for i,line in enumerate(lines,1) if s in line] for s in pin['markers']]
        if not all(hits):
            raise ValueError(key)
        url = 'https://github.com/{repo}/blob/{sha}/{path}'.format(**pin)
        out[key] = dict(url=url,sha256=hashlib.sha256(b).hexdigest(),
                        lines=dict(zip(pin['markers'],hits)))
    return out


if __name__=='__main__':
    print(json.dumps(scan(Path(sys.argv[1])),indent=2,sort_keys=True))
