"""Compare diagnostic parser with independent native tools inside disposable OI."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import zipfile

import chuwi_abi as m
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
import compare_ctf

out = Path(sys.argv[1])
with zipfile.ZipFile(next(Path.cwd().glob('GPU-RUN004-CHUWI-*.zip'))) as z:
    for line in z.read('SHA256SUMS.txt').decode().splitlines():
        h, name = line.split('  ')
        m.require(h == m.sha(z.read(name)))
    d = json.loads(z.read('abi.json'))
    (out/'vm-report.txt').write_bytes(z.read('REPORT.txt'))
m.require(d['script']==m.sha(Path(m.__file__).read_bytes()))
m.require(d['status']=='TARGET RUNTIME ABI UNVERIFIED')
native = Path('ctf-ref.txt')
with native.open('wb') as stream:
    sp.run(['ctfdump','-t','/'+m.PROVIDERS[1]],stdout=stream,check=True)
original = compare_ctf.layout(native)
rec = d['files'][m.PROVIDERS[1]]
g = rec.get('layout',{})
print('CTF v2',len(g),rec.get('ctf_error'),flush=True)
m.require(len(original)==len(g)==12)
for key, value in original.items():
    m.require(value == dict(g[key]['bits'], **{'#size':g[key]['bytes']}))
m.require(sum(len(x['bits']) for x in g.values())==446)
evidence = {'kernel':d['kernel'], 'tools':d['tools'], 'providers':{}, 'ctf':g}
for name in ['unix','genunix','specfs','gfx_private']:
    matches = [(p,v) for p,v in d['files'].items() if p.endswith('/'+name) and 'sha256' in v]
    m.require(len(matches)==1)
    p,v=matches[0]
    m.require(v['elf64le_machine']==62 and len(v['symbols'])>0)
    m.require(hashlib.sha256(Path('/'+p).read_bytes()).hexdigest()==v['sha256'])
    sym=[row for row in v['symbols'] if row[0] in m.WATCH]
    evidence['providers'][name]=dict(sha=v['sha256'], count=len(v['symbols']), watched=sym)
    print(name,len(v['symbols']),sym)
(out/'vm-proof.json').write_text(json.dumps(evidence,sort_keys=True,indent=2)+'\n')
print('VM static collector and ctfdump agree: 12 structures / 446 members')
