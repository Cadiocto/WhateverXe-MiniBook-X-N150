"""Static K02 closure. Optional private verification never exports the input."""
import csv,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run009'))
from contract import require,GPU
import kernel9 as k,readiness9 as defs,ips9
from kernel9 import load


def audit(guest,prior,diagnostic=None):
    ref=k.source(prior,'R7-R01')
    require(load(guest/'status.json')['stage']=='R10-K02','wrong kernel job')
    baseline=GPU/'evidence/run009'
    inputs={}
    for name in ['providers.tsv','sdk.sha256','ddi-abi-0.tsv','effective-ddi.mapfile',
                 'vm-proof.json','packages-before.txt']+[n+'-ctf.txt' for n in k.a.SYSTEM]:
        data=(guest/name).read_bytes()
        require(data and data==(ref/name).read_bytes(),name)
        inputs[name]=ips9.sha(data)
    require((guest/'packages-after.txt').read_bytes()==(guest/'packages-before.txt').read_bytes(),
            'changed IPS inventory')
    ip=ips9.audit(k.source(prior,'R9-U05'),prior)
    require(ip==load(baseline/'ips-match.json'),'IPS provenance')
    with (guest/'ddi-abi-0.tsv').open() as fd:
        abi=list(csv.DictReader(fd,delimiter='\t'))
    require(len(abi)==len({r['item'] for r in abi})==81 and all(
            r['match']=='True' and int(r['gcc'])==int(r['rust']) for r in abi),'DDI layout')
    log=(guest/'guest.log').read_text().splitlines()
    checks=['DDI type checks=9 cookie checks=3 wrong_type=refused runtime=NOT_TESTED',
        'uapi-check: 111 sizes, 497 offsets, 121 ioctl numbers identical; 729 lines compared, 0 differences',
        'facade-check: 41 sizes, 277 offsets, 0 ioctl numbers identical; 318 lines compared, 0 differences']
    require(set(checks)<=set(log),'DDI / UAPI / facade')
    old=load(baseline/'kernel.json')
    mods=k.static(guest)
    verify=load(baseline/'definitions.json')
    for name,row in mods.items():
        prev=old['modules'][name]
        for field in ('imports','via','sites','weak','isolated','watch'):
            require(row[field]==prev[field],name+' '+field)
        pair='isolated' if row['isolated'] else '.'
        observed=defs.read(guest/pair,name)
        require(sorted(observed)==sorted(defs.read(ref/pair,name)),name+' FUNC drift')
        require(len(observed)==verify[name]['definitions'],name+' FUNC count')
        row['definitions']=len(observed)
        row['same_elf_as_r7']=row['sha256']==prev['sha256']
    if diagnostic is not None:
        raw=k.owner.verify_owner(diagnostic,k.PRIVATE)
        rec,system=k.owner.system(raw)
        require(k.static(guest,system)==k.static(guest),'provider routes')
        live=k.owner.compare_sdk(guest,load(k.a.BASELINE),rec,system)
        for key,row in live['providers'].items():
            require(row['ctf']==old['ctf'][key] and
                    row['file_equal']==old['provider_file_equal'][key],'owner CTF or file mismatch')
    return dict(job='R10-K02',reference='R7-R01',identical_inputs=inputs,modules=mods,
                ddi_rows=len(abi),type_checks=checks,ips_files=len(ip['R7_R01']),sys_param=ip['header'],
                imports=sum(r['imports'] for r in mods.values()),
                sites=sum(sum(r['sites'].values()) for r in mods.values()),
                functions=sum(r['definitions'] for r in mods.values()),owner_runtime='BLOCKED')


if __name__=='__main__':
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
