"""Static-only comparison of trusted A1 evidence and a private owner ZIP."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import chuwi_abi as collector
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'ci'))
import compare_ctf

A1 = 'be8b145e97255fb7edfcc0d756421c1050608196'
WATCH = collector.WATCH
SYSTEM = ('unix','genunix','specfs','gfx_private')
ROTFB = 'db845048abf8ba0245ff45a023c0ca9b28f5488b442274d7955e52a560e25720'
BASELINE = HERE.parent/'evidence/run004/baseline.json'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(root):
    # This directory is a trusted extraction of Actions artifact 17171581051.
    manifest = (root/'SHA256SUMS.txt').read_bytes()
    check(collector.sha(manifest)=='4f6d8f38282c21a37e25a02e54de7e06b6767621a43d4ca553cb9b9ecc71cc0a', 'unexpected evidence list')
    for line in manifest.decode().splitlines():
        sha,name = line.split('  ',1)
        check(collector.sha((root/name).read_bytes())==sha,'A1 evidence corruption')
    m=json.loads((root/'manifest.json').read_text())
    check(m['SHA']==A1 and m['RUN_ID']=='50164333482','A1 identity')


def readelf(path):
    # Preserve type/binding/visibility/size, excluding undefined and common IDs.
    d = {}
    for line in path.read_text().splitlines():
        p=line.split()
        if len(p)<8 or not p[0].endswith(':') or p[4] not in ('GLOBAL','WEAK'):
            continue
        if p[6] in ('UND','COM') or p[5] not in ('DEFAULT','PROTECTED'):
            continue
        record=[{'NOTYPE':0,'OBJECT':1,'FUNC':2}[p[3]],1 if p[4]=='GLOBAL' else 2,
                0 if p[5]=='DEFAULT' else 3,int(p[2],0)]
        check(d.setdefault(p[7],record)==record, 'conflicting ELF records')
    return d


def resolve(order, exports, symbol):
    # Conservative subset of kobj_lookup_all(mp,name,0). Never accept duplicates
    # within the same tier solely because iteration order would pick one.
    def lookup(pool):
        return [key for key in pool if symbol in exports[key]]
    hits=lookup(order)
    if not hits:
        hits=lookup(['unix','genunix'])
    if len(hits)!=1:
        return 'ambiguous' if hits else 'missing'
    return hits[0]


def generate(root):
    verify(root)
    inv=json.loads((root/'inspection.json').read_text())
    providers={name:readelf(root/(name+'-readelf-symbols.txt')) for name in (*SYSTEM,*inv)}
    imports={}
    contracts={k:{} for k in SYSTEM}
    watched={}
    for mod,x in inv.items():
        deps=[s.rsplit('/',1)[1] for s in x['deps']]
        names=(root/(mod+'-imports.txt')).read_text().splitlines()
        check(len(names)==len(set(names))==x['imports'] and x['result']=='PASS','inventory')
        selected={}
        for name in names:
            provider=resolve(deps,providers,name)
            check(provider in providers,'missing/ambiguous A1 symbol '+name)
            selected[name]=provider
            if name in WATCH:
                check(provider==('linuxkpi' if name=='alloc_pages' else 'specfs')
                      and providers[provider][name][0]==2, 'wrong function')
                watched[name]={k:v[name] for k,v in providers.items() if name in v}
            for p in SYSTEM:
                if name in providers[p]:
                    contracts[p][name]=providers[p][name]
        imports[mod]={'deps':deps,'refs':selected}
    check(set(watched)==set(WATCH),'missing watch')
    a=compare_ctf.layout(root/'genunix-ctf.txt')
    b=compare_ctf.layout(root/'drm_core'/'ctf.txt')
    check(a==b and len(a)==12 and sum(len(x)-1 for x in a.values())==446,'bad CTF')
    g={k:{'bytes':v.pop('#size'),'bits':v} for k,v in a.items()}
    snapshot=json.loads((HERE.parent/'evidence/A1-R02.json').read_text())
    return dict(build=A1,providers=contracts,modules=imports,watch=watched,layout=g,
                hashes={Path(k).name:v for k,v in snapshot['providers'].items() if Path(k).name in SYSTEM},
                headers={k:v for k,v in snapshot['headerSHA256'].items() if k in collector.HEADERS})


def read_private(path):
    with zipfile.ZipFile(path) as z:
        names={'REPORT.txt','abi.json','SHA256SUMS.txt'}
        check(set(z.namelist())==names and len(z.namelist())==3,'bad members')
        check(all(a.file_size <= 16*1024**2 for a in z.infolist()),'size')
        lines=z.read('SHA256SUMS.txt').decode().splitlines()
        check(len(lines)==2 and set(lines)=={collector.sha(z.read(s))+'  '+s for s in names-{'SHA256SUMS.txt'}},'digest')
        d=json.loads(z.read('abi.json'))
        check(d['format']==1 and d['script']==collector.sha((HERE/'chuwi_abi.py').read_bytes()),'reader version')
        return d


def compare(base, d):
    # Never emit raw owner names, paths, hashes or addresses.
    files=d['files']
    checks={}
    def test(name, condition):
        checks[name]=bool(condition)
    test('BE',len(d['active_be'])==1)
    test('version family', d['kernel'][0]=='SunOS' and 'c893fd03ad' in d['kernel'][2])
    test('ROTFB disk',files.get(collector.ROTFB,{}).get('sha256')==ROTFB)
    for k,h in base['headers'].items():
        test(k,files.get('usr/include/'+k,{}).get('sha256')==h)
    actual={}
    for p in SYSTEM:
        paths=[s for s in collector.PROVIDERS if Path(s).name==p and files.get(s,{}).get('sha256')]
        test(p+'.one',len(paths)==1)
        test(p+'.loadedName', p in d['loaded'])
        f=files[paths[0]] if len(paths)==1 else {}
        test(p+'.file',base['hashes'][p]==f.get('sha256'))
        test(p+'.ELF',f.get('elf64le_machine')==62)
        test(p+'.boot',len(d['boot_time'])==1 and f.get('mtime',float('inf'))<=d['boot_time'][0])
        if p=='genunix':
            for key,layout in base['layout'].items():
                test('CTF.'+key,f.get('layout',{}).get(key)==layout)
        actual[p]={}
        for name,typ,bind,vis,size,defined in f.get('symbols',[]):
            if defined and bind in (1,2) and vis in (0,3) and typ!=4:
                row=[typ,bind,vis,size]
                check(actual[p].setdefault(name,row)==row,'ambiguous table')
        for name,abi in base['providers'][p].items():
            test(p+'.symbol.'+name,actual[p].get(name)==abi)
    # A1 kmods themselves are fixed. No target KMOD is read, loaded or simulated.
    for mod in base['modules']:
        actual[mod]={}
    for record in base['modules'].values():
        for name,p in record['refs'].items():
            if p not in SYSTEM:
                actual[p][name]=base['watch'].get(name,{}).get(p,[])
    for mod,record in base['modules'].items():
        for name,p in record['refs'].items():
            found=resolve(record['deps'],actual,name)
            test('route.'+mod+'.'+name,found==p)
            if name in WATCH:
                test('function.'+mod+'.'+name,found==p and actual[p][name][0]==2)
    return dict(tested=len(checks),unconfirmed=sorted(k for k,v in checks.items() if not v),
                runtime='TARGET RUNTIME ABI UNVERIFIED',installation='NOT APPROVED')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['baseline','compare'])
    parser.add_argument('path',type=Path)
    args=parser.parse_args()
    if args.action=='baseline':
        print(json.dumps(generate(args.path),sort_keys=True,separators=(',',':')))
    else:
        report=compare(json.loads(BASELINE.read_text()),read_private(args.path))
        print(json.dumps(report,indent=2,sort_keys=True))
        sys.exit(2 if report['unconfirmed'] else 0)
