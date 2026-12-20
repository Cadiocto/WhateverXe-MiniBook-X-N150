"""Compare the R12-K02 GCC declarations with P02 IPS functions and R10-K02 relocations.
This is a prototype comparison, not a reconstruction of running kernel bytes.
The parser accepts the observed GCC -aux-info subset and rejects unrecognised grammar.
"""
from pathlib import Path
from collections import Counter, defaultdict
import re, json, sys
import consumer12 as c
from consumer12 import require, read, sha
import abi11, sdk11, probe12

# In the pinned i915_illumos_con.c line 92: typedef void *i915n_callb_id_t;
CONSOLE='025b966807f2376df13d8c4ca0000c35d273d8196d4122e61ed0c5e32500a5ce'


def simple(t):
    t=' '.join(t.strip().split()).replace(' *','*')
    t=t.replace('long unsigned int','unsigned long').replace('short int','short')
    t=t.replace('(*)','*').replace(' *','*')
    if t=='volatile uint32_t*target':t='volatile uint32_t*'
    if t=='__va_list_tag*':t='struct __va_list_tag*'
    if t=='i915n_callb_id_t':t='void*'
    require(bool(re.fullmatch(r'(?:(?:const|volatile) )?(?:(?:unsigned|struct|enum) )?\w+\**|\.\.\.',t)),
            'unknown type '+repr(t))
    return t


def arguments(s):
    if s=='void':return []
    if s=='/* ??? */':return ['UNSPECIFIED']
    require(bool(s),'C unspecified arguments')
    depth=0
    fields=[]
    start=0
    for i,b in enumerate(s+','):
        depth+=(b=='(')-(b==')')
        require(depth>=0,'broken parentheses')
        if not depth and b==',':
            raw=s[start:i].strip()
            fn=re.fullmatch(r'(.+?)\s*\(\*\)\s*\((.+)\)',raw)
            fields.append(simple(fn[1])+'(*)('+','.join(arguments(fn[2]))+')' if fn else simple(raw))
            start=i+1
    require(not depth and '...' not in fields[:-1],'arguments')
    return fields


def parse(name,raw):
    t=raw.split('*/ ',1)[-1].split(' /*')[0].removeprefix('extern ').replace(' __PURE;',';')
    m=re.fullmatch(r'(.+?)\b'+re.escape(name)+r'\s*\((.*)\);',t)
    require(m is not None,'prototype '+t)
    return [simple(m[1]),*arguments(m[2])]


def render(table,key,trail=()):
    if key=='...':return key
    require(key in table and key not in trail,'CTF edge '+str(key))
    raw=table[key]
    def child(n):return render(table,int(n),(*trail,key))
    fn=re.fullmatch(r'.*\(\) returns: (\d+) args: \((.*)\)',raw)
    if fn:
        args=[] if not fn[2] else [child(i) if i!='...' else i for i in fn[2].split(', ')]
        return child(fn[1])+'(*)('+','.join(args)+')'
    ref=re.fullmatch(r'(.*) refers to (\d+)',raw)
    if ref:
        label,n=ref.groups()
        if label.startswith('typedef '):return simple(label[8:])
        if label.endswith('(*)()'):return child(n)
        if label.endswith('*') or label=='(unknown pointer)':return child(n)+'*'
        for q in ['const','volatile']:
            if label.startswith(q+' ') or label=='(unknown '+q+')':return q+' '+child(n)
        raise ValueError('unknown CTF link '+raw)
    return simple(re.split(r' encoding=| \(\d+ bytes\)| \(size=',raw)[0])


def aliases(table):
    # Only use typedefs with a unique, demonstrable direct CTF target.
    links=defaultdict(set)
    for k,v in table.items():
        m=re.fullmatch(r'typedef (\w+) refers to (\d+)',v)
        if m and m[1] in {'size_t','pgcnt_t','ulong_t','callb_id_t','avl_tree_t',
                          'cred_t','vnode_t','hat_t','uio_t','modctl_t'}:
            links[m[1]].add(render(table,int(m[2])))
    return {k:next(iter(v)) for k,v in links.items() if len(v)==1}


def expand(t,alias):
    seen=set()
    while t not in seen:
        seen.add(t)
        updated=re.sub(r'\b\w+\b',lambda m:alias.get(m[0],m[0]),t)
        if updated==t:return t
        t=updated
    raise ValueError('alias cycle')


def compare(actual,expected,aliases):
    if expected is None:return 'NO_CTF'
    if 'UNSPECIFIED' in actual:return 'UNSPECIFIED'
    if actual==expected:return 'EXACT'
    if list(map(lambda x:expand(x,aliases),actual))==list(map(lambda x:expand(x,aliases),expected)):
        return 'ALIAS'
    return 'DIFFERENT'


def headers(d,ev):
    public=read(ev/'private-header.json')
    origins=Counter()
    seen={}
    for path,digest in d['headers'].items():
        if '/sysinc/' in path or path.startswith('sdk/'):
            name=path.partition('/sysinc/')[2] or path[4:]
            expected=public.get('usr/include/'+name)
            require(expected or name=='sys/sdt.h',name)
            require(digest==(expected or sdk11.SDT)==seen.setdefault(name,digest),'SDK bytes '+name)
            origins['IPS' if expected else 'dtrace']+=1
        else:
            require(path.startswith(('drm/','isolated/')),'unexpected header')
            origins[path.partition('/')[0]]+=1
    return dict(paths=origins,unique_sdk=len(seen),public_unique=len(seen)-int('sys/sdt.h' in seen))


def audit(ev,k,trial):
    require(abi11.run(ev,k)==read(c.META/'abi11.json'),'P02 provider records')
    require(sdk11.compare(ev,k)==read(c.META/'sdk.json'),'CTF dictionaries and SDK')
    old=read(c.META/'abi11.json')['providers']
    gaps=read(c.META/'gaps.json')['names']
    parent=abi11.types((ev/'genunix-ctf.txt').read_text())
    expected={}
    for provider,info in old.items():
        table=parent|abi11.types((ev/(provider+'-ctf.txt')).read_text())
        alias=aliases(table)
        for name,entry in info['signatures'].items():
            ret,args=entry['ids']
            ids=[ret,*args]
            types=[render(table,i) for i in ids]
            expected[name]=(provider,types,alias,ids)
    d=read(trial/'consumers.json')
    require(probe12.validate(trial)['declarations']==219,'K02 trial')
    require(d['compiled']['display/i915_illumos_con']['source']==CONSOLE,'private alias')
    flags=read(c.UNITS)['flags']
    profiles={}
    for i,group in enumerate(flags):
        macros=d['macros'][str(i)]
        require(all(macros[n]=='1' for n in ('__amd64','_LP64','_KERNEL','_DDI_STRICT')) and
                macros['__SIZEOF_LONG__']==macros['__SIZEOF_POINTER__']=='8' and
                macros['__BYTE_ORDER__']=='__ORDER_LITTLE_ENDIAN__' and
                {'-m64','-mcmodel=kernel','-mno-red-zone','-nostdinc'}<=set(group),'ABI profile')
        profiles[str(i)]=dict(macros=macros,options=[f for f in group if f.startswith('-m') or 'char' in f])
    sets=defaultdict(set)
    counts=Counter()
    unresolved=Counter()
    sites=Counter()
    local=Counter()
    paths=defaultdict(set)
    active=defaultdict(set)
    for key,u in d['compiled'].items():
        decl=(trial/'consumer12'/key).with_suffix('.decl')
        require(probe12.declarations(decl.read_text(),c.function_sets())==u['decls'],'declarations '+key)
        require(all(n in d['headers'] for n in u['headers']),key)
        for name,lines in u['decls'].items():
            counts[name]+=1
            for line in lines:
                if 'i915n_callb_id_t' in line:require(u['source']==CONSOLE,'private alias origin')
                sets[name].add(tuple(parse(name,line)))
                paths[name].add(line.partition('*/')[0].split(c.BASE)[-1])
        unresolved.update(u['undefined'])
        for name,kind,add,sec,owner,length,offset in u['sites']:
            if not owner:continue
            sites[name]+=1
            if name in u['decls']:local[name]+=1
            active[name].add(key.split('/')[0])
    rows={}
    for name in sorted(sets):
        variants=sorted(sets[name])
        provider,types,alias,ids=expected.get(name,('unix',None,{},[]))
        status=compare(list(variants[0]),types,alias) if len(variants)==1 else 'CONFLICT'
        row=rows[name]=dict(provider=provider,consumer=variants,ctf=types,ids=ids,status=status,
             units=counts[name],undefined=unresolved[name],sites=sites[name],same_unit=local[name],
             profiles=sorted(active[name]),source=sorted(paths[name]))
        if types is None:
            row['header']=parse(name,gaps[name]['declaration'])
            row['header_match']=len(variants)==1 and list(variants[0])==row['header']
        if status=='ALIAS':row['expanded']=[expand(v,alias) for v in variants[0]]
    missing=sorted(expected.keys()-sets.keys())
    thunks=sorted(k for k,v in gaps.items() if v['role']=='compiler thunk')
    require(set(sets)|set(missing)|set(thunks)==set(c.function_sets()),'complete classification')
    callers=c.audit(k,trial)
    report=dict(compiler=d['gcc'],summary=Counter(r['status'] for r in rows.values()),
        declaration_units=sum(counts.values()),header_matches=sum(r.get('header_match',False) for r in rows.values()),
        signatures=len(expected),missing_consumer=missing,compiler_transitions=thunks,
        undefined_with_declaration=len(sets.keys()&unresolved.keys()),
        sites_with_prototype=sum(local.values()),sites_without_prototype={n:s for n,s in sorted((sites-local).items())},
        caller_profiles=callers['profiles'],sdk=headers(d,ev),flags=profiles,
        private_type_layout='UNVERIFIED',runtime_abi='UNVERIFIED',hardware='NOT TESTED')
    return report,rows


if __name__=='__main__':
    report,rows=audit(*map(Path,sys.argv[1:4]))
    if len(sys.argv)>4:Path(sys.argv[4]).write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
    print(json.dumps(report,indent=2,sort_keys=True))
