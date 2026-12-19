"""Private offline comparison. Only public IPS digests and match flags leave this program."""
from pathlib import Path
import hashlib,json,sys,zipfile
from ips11 import KERNEL
BASE='719ef835604c9c573c6454499cef71a71b31a9741021b823612d25c55d7610bf'


def compare(owner,ev):
    if hashlib.sha256(owner.read_bytes()).hexdigest()!=BASE:raise ValueError('owner snapshot')
    with zipfile.ZipFile(owner) as z:
        if sorted(z.namelist())!=['REPORT.txt','SHA256SUMS.txt','abi.json']:raise ValueError('set')
        for line in z.read('SHA256SUMS.txt').decode().splitlines():
            h,n=line.split()
            if hashlib.sha256(z.read(n)).hexdigest()!=h:raise ValueError('internal digest')
        obs=json.loads(z.read('abi.json'))['files']
    pkg=json.loads((ev/'ips-transfer.json').read_text())
    guest=json.loads((ev/'guest-ips.json').read_text())
    rows={}
    for path in KERNEL:
        k=Path(path).name
        digest=pkg['files']['reference/'+path]['sha256']
        if digest!=guest['providers'][k]['sha256']:raise ValueError(k)
        rows[path]=dict(ips_file_sha256=digest,same_on_disk_run004=obs[path]['sha256']==digest)
    return dict(source_sha256=BASE,scope='IPS 23344 vs RUN004 disk files only',files=rows,
                active_be_continuity='UNVERIFIED',loaded_objects='UNVERIFIED',runtime_abi='BLOCKED')


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
