"""Resolve pinned package templates for the four providers, without querying a host."""
import hashlib
import json
from pathlib import Path
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run004'))
from chuwi_abi import PROVIDERS, HEADERS

PINS = {
    'system/kernel': 'd6e87cba5185c8df845ef89a68cd7bf6329ba793',
    'system/kernel/platform': '7b1396211a3dbcbac271ab502c24bb64554b3cb9',
    'system/header': '01d4cf320dacbb3377ef388a1e44c92a54170e2d',
}


def inventory(folder):
    expected = dict(zip(PROVIDERS[:4], ['system/kernel/platform','system/kernel',
                                        'system/kernel','system/kernel/platform']))
    expected.update({'usr/include/'+p:'system/header' for p in HEADERS})
    found = {}
    for package, oid in PINS.items():
        name = package.replace('/','-')+'.p5m'
        raw = (folder/name).read_bytes()
        if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() != oid:
            raise ValueError('manifest pin '+name)
        text = raw.decode()
        if 'set name=pkg.fmri value=pkg:/'+package+'@$(PKGVERS)' not in text:
            raise ValueError('FMRI '+name)
        for n,line in enumerate(text.splitlines(),1):
            m = re.match(r'^(?:\$\(i386_ONLY\))?file path=(\S+)',line)
            if not m:
                continue
            path = m[1].replace('$(ARCH64)','amd64')
            if path in expected:
                if path in found or package != expected[path]:
                    raise ValueError('conflict '+path)
                found[path] = dict(package=package,line=n)
    if found.keys() != expected.keys():
        raise ValueError('missing '+str(expected.keys()-found.keys()))
    return dict(gate='c893fd03ad8b8be59f62b9f3a1573835ff5b1b67',blobs=PINS,files=found,
                device_fmri='UNKNOWN',active_be_objects='UNVERIFIED')


if __name__ == '__main__':
    print(json.dumps(inventory(Path(sys.argv[1])),indent=2,sort_keys=True))
