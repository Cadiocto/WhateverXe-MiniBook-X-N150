"""Cross-check only package identities. No host paths or raw diagnostic data emitted."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run007'))
from provenance import TARGET, AUX, package, audit


def compare(guest):
    base=json.loads((HERE.parent/'evidence/run007/provenance.json').read_text())
    records={}
    for name in (AUX[0],*TARGET):
        info=base['records'][name]
        current=package(guest,name)
        if current is None or current!=info['vm']:
            raise ValueError('reassess guest '+name)
        records[name]=dict(snapshot=info['snapshot'],guest=current)
    return dict(records=records,missing=list(TARGET),kernel='BLOCKED',runtime='UNVERIFIED')


def inspect(baseline,vm):
    summary=audit(baseline,vm)
    with zipfile.ZipFile(baseline) as z:
        files=[n for n in z.namelist() if not n.endswith('/')]
        count=sum(len(re.findall(rb'(?:system/kernel(?:/platform)?|system/header)@[0-9]',z.read(f)))
                  for f in files)
    if count:
        raise ValueError('new FMRI evidence available')
    result=compare((vm/'packages-before.txt').read_text())
    result.update(baseline_sha256=summary['baseline_sha256'],files=len(files),target_fmris=count,
                  guest_sha256=summary['vm_packages_sha256'])
    return result


if __name__=='__main__':
    print(json.dumps(inspect(*map(Path,sys.argv[1:])),indent=2))
