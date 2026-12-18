"""Reconcile R7-R01 modules, the isolated pair, and authorized owner aggregates."""
from collections import Counter
import hashlib,json,re,sys
from pathlib import Path
from contract import GPU,require
import ips,getparam_review
sys.path.insert(0,str(GPU/'run004'))
import owner_summary as owner
from owner_summary import a,load
DATA=GPU/'evidence'
PRIVATE='719ef835604c9c573c6454499cef71a71b31a9741021b823612d25c55d7610bf'


def source(evidence,prefix):
    path,=[p for p in evidence.glob(prefix+'-*') if (p/'status.json').is_file()]
    require(load(path/'status.json')['execution']=='PASS',prefix)
    return path


def sdk(path):
    rows=[line.split('  ',1) for line in (path/'sdk.sha256').read_text().splitlines()]
    result={name:digest for digest,name in rows}
    require(len(rows)==len(result) and all(re.fullmatch('[0-9a-f]{64}',v)
                                        for v in result.values()),'unique SDK files')
    return result


def compare_sdk(debug,release,latest):
    debug,release,current=map(sdk,(debug,release,latest))
    require(debug==release,'different A1/N4 SDKs')
    overlap=set(debug)&set(current)
    diff=sorted(n for n in overlap if debug[n]!=current[n])
    needed=(latest/'headers-used.txt').read_text().splitlines()
    matched={n:sorted(l.split('/intel/')[-1].split('/sysinc/')[0] for l in needed
                      if l.endswith('/sysinc/'+n)) for n in diff}
    subset={n:current[n] for n in a.collector.HEADERS}
    require(subset==load(a.BASELINE)['headers'],'12-header delta')
    return dict(clean=len(debug),installed_vm=len(current),common=len(overlap),
                same=len(overlap)-len(diff),diff={n:dict(clean=debug[n],vm=current[n],
                used=matched[n]) for n in diff},selected=subset,owner='12 files unavailable')


def static(guest,system=None):
    ref=load(a.BASELINE)['modules']
    files=load(guest/'inspection.json')
    alt=guest/'isolated'
    pair=load(alt/'inspection.json')
    require(set(files)==set(ref) and set(pair)=={'headless','display'},'module selection')
    providers={n:a.readelf(guest/(n+'-readelf-symbols.txt')) for n in a.SYSTEM}
    if system is not None:
        providers.update(system)
    for name in files:
        base=alt if name in pair else guest
        providers[name]=a.readelf(base/(name+'-readelf-symbols.txt'))
    result={}
    for name,row in {**files,**pair}.items():
        base=alt if name in pair else guest
        names=set((base/(name+'-imports.txt')).read_text().splitlines())
        deps=[Path(x).name for x in row['deps']]
        require(row['result']=='PASS' and all(row['checks'].values()) and not row['unresolved']
                and len(names)==row['imports'] and deps==ref[name]['deps'],name)
        route={sym:a.resolve(deps,providers,sym) for sym in names}
        require(route==ref[name]['refs'],name+' different reference providers')
        events=Counter()
        used=set()
        watch={}
        with (base/name/'elfdump-r.txt').open() as stream:
            for line in stream:
                item=line.split()
                if len(item)<5 or not item[0].startswith('R_AMD64_') or item[4] not in names:
                    continue
                kind,site,addend,section,sym=item[:5]
                used.add(sym)
                source=route[sym]
                events[kind]+=1
                if sym in a.WATCH:
                    require(providers[source][sym][0]==2 and
                            source==('linuxkpi' if sym=='alloc_pages' else 'specfs'),'wrong provider')
                    watch.setdefault(sym,[]).append([source,kind,section,site])
        require(used==names,'unreferenced import')
        result[name]=dict(sha256=row['sha256'],isolated=base==alt,imports=len(names),weak=row['weak'],
                          via=dict(Counter(route.values())),sites=dict(events),watch=watch)
    return result


def summarize(evidence,private=None):
    latest=source(evidence,'R7-R01')
    debug=source(evidence,'A1-R02')
    release=source(evidence,'N4-R01')
    r8=source(evidence,'R8-S10')
    boot=source(evidence,'R4-R03')
    old=load(DATA/'run004/owner-summary.json')
    if private is not None:
        snapshot,diagnostic=private
        require(ips.inspect(snapshot,r8)==load(DATA/'run008/ips.json'),'owner snapshot')
        data=owner.verify_owner(diagnostic,PRIVATE)
        require(owner.summarize(data,debug,release,boot,source(evidence,'A0-R06'))==old,
                'owner aggregate changed')
        rec,defs=owner.system(data)
        live=owner.compare_sdk(latest,load(a.BASELINE),rec,defs)
        for k,r in live['providers'].items():
            for field,value in r.items():
                if field!='reloc_histogram_equal':
                    require(value==old['VM']['providers'][k][field],'owner '+k+' '+field)
        require(static(latest,defs)==static(latest),'static routes with disk providers')
    for n in a.SYSTEM:
        for suffix in ('-readelf-symbols.txt','-sections.json'):
            require((boot/(n+suffix)).read_bytes()==(latest/(n+suffix)).read_bytes(),n+' reference change')
    require((boot/'providers.tsv').read_bytes()==(latest/'providers.tsv').read_bytes(),'provider hashes')
    mods=static(latest)
    require(all(v['via']==old['VM']['routes'][k]['via'] for k,v in mods.items()),'system routes')
    sdk_check=compare_sdk(debug,release,latest)
    total=sum(v['imports'] for v in mods.values())
    sites=sum(sum(v['sites'].values()) for v in mods.values())
    require(total==1769 and sum(bool(v['watch']) for v in mods.values())==3,'watch set')
    return dict(modules=mods,imports=total,sites=sites,sdk=sdk_check,
                snapshot=load(DATA/'run008/ips.json'),private_transport=PRIVATE,
                owner_evidence_sha256=hashlib.sha256((DATA/'run004/owner-summary.json').read_bytes()).hexdigest(),
                ctf={k:v['ctf'] for k,v in old['VM']['providers'].items()},
                provider_file_equal={k:v['file_equal'] for k,v in old['VM']['providers'].items()},
                getparam=getparam_review.audit(r8,latest/'isolated')['modules'],
                owner_runtime_abi='UNVERIFIED',device='BLOCKED')


if __name__=='__main__':
    require(len(sys.argv) in (2,4),'evidence [baseline diagnostic]')
    print(json.dumps(summarize(Path(sys.argv[1]),tuple(map(Path,sys.argv[2:])) or None),
                     indent=2,sort_keys=True))
