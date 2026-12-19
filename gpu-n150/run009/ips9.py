"""Reconcile installed IPS objects with R7-R01. Never infer the owner's ABI."""
from pathlib import Path
import json,sys,hashlib
import identity9
from contract import require,GPU
from kernel9 import source
BASE='3984aaa66a640cd10d630410d360744c87a888ef37d170e266f2dda2e2070823'
INSTALLED='688cec9afb81140512aa951b94e6ecc688ec66b01b6918d1da23dc2b2e31f2b2'
PARAM='usr/include/sys/param.h'
OLD=b'#define\tDEFAULT_MAXPID\t30000'
NEW=b'#define\tDEFAULT_MAXPID\t999999'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def match(param,raw=None):
    ref=json.loads((GPU/'evidence/run009/param-source.json').read_text())
    require(ref['sha256']==BASE and param['sha256']==INSTALLED and
            ref['lines']==param['lines']==len(ref['line_sha256'])==len(param['line_sha256'])==514,
            'header identities')
    diff=[i for i,(l,r) in enumerate(zip(ref['line_sha256'],param['line_sha256']),1) if l!=r]
    require(diff==[120] and ref['line_sha256'][119]==sha(OLD) and param['line_sha256'][119]==sha(NEW)
            and param['noncomment']!=ref['noncomment'],'DEFAULT_MAXPID delta')
    if raw is not None:
        require(raw.count(OLD)==1 and identity9.signature(raw)==ref and
                identity9.signature(raw.replace(OLD,NEW))==param,'exact header reconstruction')
    return dict(lines=514,changed=diff,clean=BASE,vm=INSTALLED,old=OLD.decode(),new=NEW.decode())


def audit(ev,root,raw=None):
    prior=source(root,'R7-R01')
    headers={k:v for v,k in (l.split('  ',1) for l in (prior/'sdk.sha256').read_text().splitlines())}
    providers=dict(l.split('\t') for l in (prior/'providers.tsv').read_text().splitlines())
    proof=(ev/'r9-identity.json').read_bytes()
    require(sha(proof)==json.loads((ev/'r8-trials.json').read_text())['inventory']['identity9'],
            'manifest digest')
    guest=json.loads(proof)
    require(guest['guest_files']=='MATCH' and guest['owner']=='BLOCKED'
            and set(guest['packages'])==set(identity9.PACKAGES[1:]),'scope')
    files={}
    for package,row in guest['packages'].items():
        names={n for n,pkg in identity9.TARGETS.items() if pkg==package}
        require(row['rc']==0 and row['missing']==[] and set(row['files'])==names,'IPS '+package)
        for name,obj in row['files'].items():
            reference=headers[name.removeprefix('usr/include/')] if name.startswith('usr/include/') else providers[name]
            require(obj['content_checked']=={'sha1':True,'sha512_256':True}
                    and obj['sha256']==reference,name)
            files[name]=reference
    require(len(files)==17 and files[PARAM]==INSTALLED,'previous VM inventory')
    return dict(ips='MATCH',R7_R01=files,header=match(guest['param'],raw),owner='BLOCKED')


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    print(json.dumps(audit(*args[:2],args[2].read_bytes() if len(args)==3 else None),
                     indent=2,sort_keys=True))
