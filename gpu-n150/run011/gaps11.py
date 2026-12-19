"""Map absent provider signatures to SDK text and to existing K02 consumers."""
from collections import Counter
import json,re,sys
from pathlib import Path
import abi11
from git11 import sha,read,require,oid

HERE=Path(__file__).resolve().parent
REFERENCE=HERE/'upstream/illumos'
HEADERS={'atomic':('atomic_dec_32','atomic_dec_32_nv','atomic_inc_32','atomic_inc_32_nv','membar_producer'),
         'mutex':('mutex_enter','mutex_exit','mutex_tryenter'),'random':('random_get_pseudo_bytes',),
         'rwlock':('rw_enter','rw_exit'),'systm':('bcopy','bzero','strlen')}
THUNKS={'__x86_indirect_thunk_'+r for r in 'r11 r12 r13 r14 r15 r8 r9 rax rbx rcx rdx rsi'.split()}
DECLARED={name for row in HEADERS.values() for name in row}
GATE='c893fd03ad8b8be59f62b9f3a1573835ff5b1b67'


def declarations(path,names):
    rows={}
    for i,line in enumerate(path.read_text().splitlines(),1):
        for name in names:
            if re.fullmatch(r'[A-Za-z0-9_ \t*]+\b'+name+r'\([^()]*\)(?: __PURE)?;',line):
                require(name not in rows,'ambiguous declaration '+name)
                rows[name]=dict(line=i,declaration=' '.join(line.split()))
    require(set(rows)==set(names),'missing declaration')
    return rows


def analyze(ev,k):
    src=abi11.run(ev,k)
    missing=src['providers']['unix']['no_signature']
    vm=read(HERE.parent/'evidence/run011/P03-control.json')['comparison']['unix']
    require(sorted(THUNKS|DECLARED)==missing==vm['absent_both'],'provider coverage')
    files=read(ev/'private-header.json')
    sdk=abi11.k.sdk(k)
    inputs=(k/'headers-used.txt').read_text().splitlines()
    result={'provider_ctf':'UNVERIFIED','runtime_abi':'UNVERIFIED','gate':GATE,'headers':{},'names':{}}
    for key,names in HEADERS.items():
        name='sys/'+key+'.h'
        path=REFERENCE/name
        require(sha(path)==files['usr/include/'+name]==sdk[name],name+' SDK bytes')
        result['headers'][name]=dict(sha256=sha(path),blob=oid(path.read_bytes()),
             src='usr/src/uts/common/'+name,
             sysinc_in_k02=sorted(s.split('/intel/')[-1].split('/sysinc/')[0] for s in inputs
                                 if s.endswith('/sysinc/'+name)))
        for symbol,row in declarations(path,names).items():
            result['names'][symbol]=dict(role='SDK declaration only',file=name,**row)
    result['names'].update({x:dict(role='compiler thunk') for x in THUNKS})
    log=(k/'guest.log').read_text(errors='replace').splitlines()
    flags=['-mindirect-branch=thunk-extern','-mindirect-branch-register']
    matches=sum(all(x in l.split() for x in flags) for l in log if 'gcc ' in l)
    require(matches,'no compiler evidence')
    result['compiler']=dict(flags=flags,log_rows=matches)
    refs=read(abi11.k.a.BASELINE)['modules']
    for name,row in result['names'].items():
        routes={}
        for module,base in refs.items():
            if base['refs'].get(name)=='unix':routes[module]=Counter()
        require(routes,'no consumers '+name)
        row['consumers']=routes
    for module in refs:
        base=k/'isolated' if module in ('display','headless') else k
        for line in (base/module/'elfdump-r.txt').read_text().splitlines():
            fields=line.split()
            if len(fields)<5 or not fields[0].startswith('R_AMD64_'):continue
            kind,site,addend,section,sym=fields[:5]
            if sym in result['names']:
                result['names'][sym]['consumers'][module][kind]+=1
    counts=Counter()
    for name,row in result['names'].items():
        require(all(row['consumers'].values()),'no site '+name)
        counts[row['role']]+=sum(sum(v.values()) for v in row['consumers'].values())
    result['relocations']=counts
    return result


if __name__=='__main__':print(json.dumps(analyze(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
