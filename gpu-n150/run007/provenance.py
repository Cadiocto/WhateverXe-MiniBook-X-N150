"""Private baseline replay. Emit only approved package records and aggregate facts."""
from pathlib import Path
import hashlib
import json
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
OLD = json.loads((HERE.parent/'evidence/run006/platform.json').read_text())
TARGET = ('system/kernel','system/kernel/platform','system/header')
AUX = ('consolidation/osnet/osnet-incorporation','system/microcode/intel',
       'developer/build/make','system/library/python/libbe-39',
       'system/library/python/solaris-39','system/library/python/zfs-39')


def package(raw,name):
    matches = re.findall(r'^pkg://openindiana\.org/'+re.escape(name)+
                         r'@(\d+(?:\.\d+)*-\d+(?:\.\d+)*:\d{8}T\d{6}Z)\s+i\S*\s*$',raw,re.M)
    if len(matches)>1:
        raise ValueError('duplicate '+name)
    return matches[0] if matches else None


def audit(baseline, vm):
    if hashlib.sha256(baseline.read_bytes()).hexdigest()!=OLD['inputs'][0]:
        raise ValueError('unexpected baseline')
    with zipfile.ZipFile(baseline) as z:
        def read(name):
            path, = [p for p in z.namelist() if Path(p).name==name]
            return z.read(path).decode('utf-8')
        raw = '\n'.join(read(x+'.txt') for x in ('packages','build-packages','package-incorporations'))
        bios = read('bios-info.txt')
        bes = re.findall(r'^\S+\s+NR\s+/\s+',read('boot-environments.txt'),re.M)
        if ('DNN20A V2.51' not in bios or '04/16/2025' not in bios or len(bes)!=1 or
                'heads/master-0-gc893fd03ad-dirty' not in read('kernel-version.txt')):
            raise ValueError('snapshot identity')
    guest = (vm/'packages-before.txt').read_text()
    records = {k:dict(snapshot=package(raw,k),vm=package(guest,k)) for k in AUX+TARGET}
    if not all('.23344:' in records[k]['snapshot'] for k in AUX):
        raise ValueError('snapshot branch')
    if any(records[k]['snapshot'] or records[k]['vm']!=OLD['vm'][k] for k in TARGET):
        raise ValueError('reassess target packages')
    return dict(records=records,baseline_sha256=OLD['inputs'][0],active_NR_root=len(bes),
                header_in_filter='system/header' in raw,header_version='UNVERIFIED',
                kernel_tag='heads/master-0-gc893fd03ad-dirty',bios='DNN20A V2.51 2025-04-16',
                vm_packages_sha256=hashlib.sha256(guest.encode()).hexdigest(),
                target_runtime_abi='UNVERIFIED',status='BLOCKED')


if __name__=='__main__':
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
