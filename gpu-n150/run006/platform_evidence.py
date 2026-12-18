"""Private offline replay. Only allow-listed package versions and counts leave memory."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

PINS = ['e09818b0094f928f7e85526cf58cd574f5273492d1a6c239e42b4139c94bbb6b',
        '719ef835604c9c573c6454499cef71a71b31a9741021b823612d25c55d7610bf']
NAMES = ['entire','consolidation/osnet/osnet-incorporation','system/kernel',
         'system/kernel/platform','system/header']


def require(condition):
    if not condition:
        raise ValueError('input or structure differs from accepted diagnostics')


def versions(text):
    out = {}
    for key in NAMES:
        found = re.findall(r'^pkg://openindiana\.org/'+re.escape(key)+
                           r'@([0-9.:-]+T[0-9]+Z)\s+i--\s*$',text,re.M)
        require(len(found)<=1)
        if found:
            out[key] = found[0]
    return out


def tables(data, sig):
    result = []
    for row in data.splitlines():
        m = re.match(r'^ +([0-9a-fA-F]+): (.*)',row)
        if not m:
            continue
        off = int(m[1],16)
        if not off:
            result.append(bytearray())
        require(len(result[-1])==off)
        result[-1].extend(bytes.fromhex(m[2][:47]))
    for t in result:
        require(t[:4]==sig and int.from_bytes(t[4:8],'little')==len(t) and sum(t)%256==0)
    return result


def summarize(base,abi,vm):
    require([hashlib.sha256(p.read_bytes()).hexdigest() for p in (base,abi)]==PINS)
    with zipfile.ZipFile(base) as z, zipfile.ZipFile(abi) as a:
        require(z.testzip() is None and a.testzip() is None)
        def read(name):
            path, = (n for n in z.namelist() if Path(n).name==name)
            return z.read(path).decode('utf-8')
        inc = versions(read('package-incorporations.txt'))
        require(set(inc)==set(NAMES[:2]))
        d = json.loads(a.read('abi.json'))
        require(d['tools']['pkg']==3 and not d['packages'])
        aml = tables(read('acpi-DSDT.txt'),b'DSDT')+tables(read('acpi-SSDT.txt'),b'SSDT')
        require(len(aml)==14)
        markers = ['MIPI','mipi-sdw','MipiCam','UMIpINUM','mipi-dsi','DSI','EDPV','$VBT']
        counts = {s:sum(t.lower().count(s.lower().encode()) for t in aml) for s in markers}
        require('No EDID exposed' in read('edid-extraction.txt'))
        ref = versions((vm/'packages-before.txt').read_text())
        require(set(ref)==set(NAMES))
        return dict(inputs=PINS, snapshot=inc, vm=ref, comparison={k:v==ref[k] for k,v in inc.items()},
                    chuwi_kernel_packages='UNVERIFIED', v1_combined_exit=3,
                    acpi=dict(tables=len(aml),bytes=sum(map(len,aml)),casefolded_counts=counts),
                    transport='UNKNOWN',runtime='NOT TESTED')


if __name__=='__main__':
    print(json.dumps(summarize(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
