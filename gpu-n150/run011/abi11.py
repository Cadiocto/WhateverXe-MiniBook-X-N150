"""Rebind the exact K02 lists to P02 IPS providers without opening any device."""
from collections import Counter
import hashlib,json,re,sys
from pathlib import Path
from ips11 import KERNEL,GPU,files,sha
sys.path.insert(0,str(GPU/'run009'))
import kernel9 as k
from contract import require
from compare_ctf import layout

PROVIDERS=tuple(Path(n).name for n in KERNEL)


def exports(text):
    require('Symbol Table Section:  .symtab' in text,'missing static symbols')
    raw=text.split('Symbol Table Section:  .symtab')[-1]
    result={}
    entries={}
    for l in raw.splitlines():
        fields=l.split()
        if len(fields)!=9 or not re.fullmatch(r'\[\d+\]',fields[0]):continue
        pos,addr,size,kind,bind,vis,version,section,name=fields
        if kind=='FUNC':entries[int(pos[1:-1])]=name
        if section in ('UNDEF','COMMON','COM') or bind not in ('GLOB','WEAK') or vis not in ('D','P'):
            continue
        row=[{'NOTY':0,'OBJT':1,'FUNC':2}[kind],1 if bind=='GLOB' else 2,0 if vis=='D' else 3,int(size,16)]
        require(result.setdefault(name,row)==row,'ambiguous '+name)
    return result,entries


def functions(text,entries):
    rows={}
    for name,i,ret,args in re.findall(r'^  \[\d+\] (\S+) \((\d+)\) returns: (\d+) args: \((.*?)\)$',text,re.M):
        if entries.get(int(i))!=name:continue
        rows[name]=[int(ret),[int(a) if a.isdecimal() else a for a in args.split(', ') if a]]
    return rows


def types(text):
    return {int(i):desc for i,desc in re.findall(r'^  [<\[](\d+)[>\]] (.*)$',text,re.M)}


def run(ev,old):
    load=lambda f:json.loads(f.read_text())
    transfer=load(ev/'ips-transfer.json')
    guest=load(ev/'guest-ips.json')
    sums=load(GPU/'evidence/run011/owner-match.json')['files']
    private=load(ev/'private-header.json')
    def manifest(name):
        rec=transfer['manifests'][name]
        data=(ev/'manifests11'/(name+'.p5m')).read_bytes()
        require(sha(data)==rec['sha256'] and rec['identity'] in data.decode().splitlines()[0],'manifest '+name)
        return data.decode()
    headers=[dict(files(manifest(n))) for n in ('system_header-23344-0','system_header-23356-installed')]
    require(headers[0]==headers[1] and headers[0].keys()==private.keys() and len(private)==1604 and
            guest['sdk']['algorithms']==['sha1','sha512_256'],'public header files')
    target=manifest('system_kernel-23344-0')+'\n'+manifest('system_kernel_platform-23344-0')
    source=dict(files(target))
    refs=load(k.a.BASELINE)['modules']
    result={}
    systems={}
    parent=types((ev/'genunix-ctf.txt').read_text())
    for path in KERNEL:
        key=Path(path).name
        item=transfer['files']['reference/'+path]
        require(sums[path]['same_on_disk_run004'] and
                sums[path]['ips_file_sha256']==item['sha256']==guest['providers'][key]['sha256'] and
                all(item[q]==h for q,h in source[path].items()),'IPS digest '+path)
        def read(name):
            r=guest['providers'][key][name]
            b=(ev/(key+'-'+name+'.txt')).read_bytes()
            require(r['rc']==0 and sha(b)==r['sha256'],name)
            return b.decode()
        sym,entries=exports(read('symbols'))
        systems[key]=sym
        oldsym=k.a.readelf(old/(key+'-readelf-symbols.txt'))
        used=sorted({n for m in refs.values() for n,p in m['refs'].items() if p==key})
        require(all(oldsym[n][:3]==sym[n][:3] for n in used),'binding/type/visibility')
        names=[n for n in used if sym[n][0]==2]
        fn=functions(read('functions'),entries)
        table=types(read('ctf'))
        # Parent IDs of ELF children refer to genunix, not the VM's dictionary.
        if key!='genunix':table={**parent,**table}
        signatures={}
        unresolved=[]
        for n in names:
            if n not in fn:continue
            ret,args=fn[n]
            desc=[table.get(i,str(i) if i=='...' else None) for i in [ret,*args]]
            if None in desc:unresolved.append(n)
            signatures[n]=dict(ids=fn[n],top_level_types=desc)
        left,right=[layout(d/(key+'-ctf.txt')) for d in (ev,old)]
        same=[n for n in left if left[n]==right.get(n)]
        rel=Counter(re.findall(r'^\s+(R_AMD64_\w+)\s',read('relocs'),re.M))
        result[key]=dict(file=item['sha256'],imports=len(used),functions=len(names),
                size_changes=sum(oldsym[n][3]!=sym[n][3] for n in used),
                signatures=signatures,no_signature=sorted(set(names)-set(signatures)),
                unknown_ids=unresolved,selected_structs=sorted(same),
                offsets=sum(len(left[n])-1 for n in same),layout_difference=sorted((set(left)|set(right))-set(same)),
                provider_relocations=dict(rel))
    mods=k.static(old,systems)
    require(mods==k.static(old),'module bindings changed')
    return dict(target='23344',control='K02 23356',header_files=len(private),providers=result,
                imports=sum(r['imports'] for r in mods.values()),module_sites=sum(sum(r['sites'].values()) for r in mods.values()),
                runtime='UNVERIFIED',admission='BLOCKED')


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
