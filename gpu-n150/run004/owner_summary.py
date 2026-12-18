"""Private v1 input, public aggregate only. Never copy identifiers from the ZIP."""
import argparse
from pathlib import Path
import collections
import hashlib
import json
import zipfile

import abi as a
from abi import check, SYSTEM, WATCH


def load(path):
    return json.loads(path.read_text())


def verify_owner(path, digest):
    check(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'private transport')
    data=a.read_private(path)
    with zipfile.ZipFile(path) as z:
        check(z.testzip() is None,'private CRC')
    return data


def system(data):
    records={}
    symbols={}
    for k in SYSTEM:
        paths=[s for s in a.collector.PROVIDERS if Path(s).name==k and
               'sha256' in data['files'][s]]
        check(len(paths)==1,'ambiguous or missing file')
        rec=records[k]=data['files'][paths[0]]
        check(rec['elf64le_machine']==62 and rec['type']==(2 if k=='unix' else 1),'machine')
        symbols[k]={}
        for name,typ,bind,vis,size,defined in rec['symbols']:
            if defined and bind in (1,2) and vis in (0,3) and typ!=4:
                row=[typ,bind,vis,size]
                check(symbols[k].setdefault(name,row)==row,'nonunique definition')
    return records,symbols


def ctf(root,k,rec):
    expect=a.compare_ctf.layout(root/(k+'-ctf.txt'))
    observed=rec.get('layout',{})
    valid={name for name,fields in expect.items() if name in observed and
           fields==dict(observed[name]['bits'], **{'#size':observed[name]['bytes']})}
    return dict(reference=len(expect), matched=len(valid),
                bits_checked=sum(len(expect[n])-1 for n in valid),
                parser='unsupported' if 'ctf_error' in rec else 'read',
                complete=bool(expect) and set(expect)==set(observed)==valid)


def route(root,baseline,defs):
    # Rebuild tables from original ELF evidence. Do not copy A1 resolution decisions.
    result={}
    inspection=load(root/'inspection.json')
    check(set(inspection)==set(baseline['modules']),'module set')
    loaded=dict(defs)
    for k in inspection:
        loaded[k]=a.readelf(root/(k+'-readelf-symbols.txt'))
    for k,x in inspection.items():
        check(x['result']=='PASS','ELF')
        order=[dep.split('/')[-1] for dep in x['deps']]
        names=(root/(k+'-imports.txt')).read_text().splitlines()
        check(len(names)==x['imports']==len(set(names)),'import count')
        expected=baseline['modules'][k]
        check(order==expected['deps'] and set(names)==set(expected['refs']),'contract drift')
        actual={n:a.resolve(order,loaded,n) for n in names}
        selected={}
        for n in WATCH:
            if n not in actual:
                continue
            provider=actual[n]
            check(provider==('linuxkpi' if n=='alloc_pages' else 'specfs'),'unsafe provider')
            check(loaded[provider][n][0]==2,'not a function')
            selected[n]=provider
        check(actual==expected['refs'],'missing or changed provider')
        result[k]=dict(count=len(names), via=dict(collections.Counter(actual.values())), watch=selected)
    return result


def compare_sdk(root,baseline,records,symbols,proof_dir=None):
    providers={Path(k).name:v for k,v in (s.split('\t') for s in (root/'providers.tsv').read_text().splitlines())}
    evidence=(proof_dir or root)/'sdk-proof.json'
    proof=load(evidence) if evidence.is_file() else {}
    if proof_dir:
        check(set(proof)==set(SYSTEM),'expected boot proof')
    for k,item in proof.items():
        check(item['sha256']==providers[k],'different reference')
    result={}
    for k in SYSTEM:
        rec=records[k]
        sections={r['name']:r['sha256'] for r in load(root/(k+'-sections.json'))}
        ref=a.readelf(root/(k+'-readelf-symbols.txt'))
        d=symbols[k]
        common=d.keys() & ref.keys()
        focus=baseline['providers'][k].keys()
        sizes=collections.Counter()
        for n in common & focus:
            if ref[n][3]!=d[n][3]:
                sizes['function' if ref[n][0]==2 else 'other']+=1
        result[k]=dict(file_equal=rec['sha256']==providers[k],
            sections_equal={name:sections[name]==rec['sections'].get(name) for name in
                ('.text','.data','.rodata','.symtab','.dynsym','.SUNW_ctf') if name in sections},
            ctf=ctf(root,k,rec), exports_common=len(common),
            only_reference=len(ref.keys()-d.keys()), only_device=len(d.keys()-ref.keys()),
            all_kind_binding_visibility_delta=sum(ref[n][:3]!=d[n][:3] for n in common),
            all_size_delta=sum(ref[n][3]!=d[n][3] for n in common),
            contract_common=len(common & focus), contract_reference_only=len((ref.keys()-d.keys())&focus),
            contract_owner_only=len((d.keys()-ref.keys())&focus),
            contract_kind_binding_visibility_delta=sum(ref[n][:3]!=d[n][:3] for n in common & focus),
            contract_size_delta=dict(sizes),
            reference_watch={n:ref[n] for n in WATCH if n in ref},
            reloc_histogram_equal=(rec['relocations']==proof[k]['relocations'] if proof else None))
    routes=route(root,baseline,symbols)
    return dict(run=load(root/'manifest.json')['RUN_ID'], providers=result, routes=routes,
                total=sum(x['count'] for x in routes.values()))

def summarize(data,debug,release=None,vm=None,a0=None):
    base=a.generate(debug)
    check(base==load(a.BASELINE),'A1 contract')
    records,symbols=system(data)
    checks=a.compare(base,data)
    result=dict(transport='SHA256, CRC, 2/2 entries and collector hash checked',
                runtime=checks['runtime'], installation=checks['installation'],
                a1_conditions=checks['tested'], a1_open=len(checks['unconfirmed']),
                one_BE=len(data['active_be'])==1,
                release_family=data['kernel'][:3]==['SunOS','5.11','illumos-c893fd03ad'],
                rotfb=data['files'][a.collector.ROTFB].get('sha256')==a.ROTFB,
                loaded_names=sum(k in data['loaded'] for k in SYSTEM),
                before_boot=sum(len(data['boot_time'])==1 and f['mtime']<=data['boot_time'][0]
                                for f in records.values()),
                headers_not_found=sum(data['files']['usr/include/'+p].get('error')=='FileNotFoundError'
                                      for p in a.collector.HEADERS),
                pkg_return=data['tools']['pkg'] if type(data['tools']['pkg']) is int else None,
                ctf_functions_available=any(r.get('ctf_functions') for r in records.values()),
                watch={k:{n:symbols[k][n] for n in WATCH if n in symbols[k]} for k in SYSTEM},
                A1=compare_sdk(debug,base,records,symbols))
    if release:
        import verify_run
        manifest=load(release/'manifest.json')
        check(verify_run.verify(release,manifest['SHA'])['sdk']=='non-DEBUG','release')
        result['N4']=compare_sdk(release,base,records,symbols)
    if vm:
        import verify_run
        import subprocess as sp
        import sys
        check(a0 and a.collector.sha((a0/'SHA256SUMS.txt').read_bytes())==
              '4347d0427dcb0ed774715a03be1db0eff1e0859f72b74c0443ca33e9dd5d7794','A0 manifest')
        for path in (a0,vm):
            sp.run([sys.executable,'-B',a.HERE.parent/'ci/verify.py','SHA256SUMS.txt'],
                   cwd=path,check=True,stdout=sp.DEVNULL)
        check(load(a0/'manifest.json')['RUN_ID']=='50152252293','A0')
        check(load(vm/'manifest.json')['request']['stage'].startswith('R4-R'),'VM')
        check(load(vm/'status.json')['guest'][:2]==['complete','0'],'guest')
        for name in ['providers.tsv','sdk.sha256']+[k+'-ctf.txt' for k in SYSTEM]:
            check((a0/name).read_bytes()==(vm/name).read_bytes(),name)
        for k,x in load(a0/'inspection.json').items():
            check(load(vm/'inspection.json')[k]['sha256']==x['sha256'],'different A0 module')
        result['VM']=compare_sdk(vm,base,records,symbols,release/'boot-ref' if release else None)
        result['VM']['A0_provider_hashes_verified']=True
        if (vm/'version-proof.json').is_file():
            verify_run.verify(vm,load(vm/'manifest.json')['SHA'])
            padded=load(vm/'padded-unix.json')
            result['VM']['unix_ctf_reference_matches']=(
                records['unix']['sections']['.SUNW_ctf']==padded['section'] and
                records['genunix']['sections']['.SUNW_ctf']==next(x['sha256'] for x in
                    load(vm/'genunix-sections.json') if x['name']=='.SUNW_ctf'))
            proof=load(vm/'version-proof.json')
            selected=records['unix']['sections']['.data']
            result['VM']['version_probe']={
                'matches_original':selected==proof['data'][-1]['digest'],
                'matches_target':selected==proof['target'],
                'matches_control':selected==proof['control']}
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('private',type=Path)
    p.add_argument('sha256')
    p.add_argument('debug',type=Path)
    p.add_argument('release',type=Path,nargs='?')
    p.add_argument('--vm',type=Path)
    p.add_argument('--a0',type=Path)
    args=p.parse_args()
    d=verify_owner(args.private,args.sha256)
    print(json.dumps(summarize(d,args.debug,args.release,args.vm,args.a0),indent=2,sort_keys=True))
