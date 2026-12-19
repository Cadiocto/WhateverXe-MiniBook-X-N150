"""Compare complete text dictionaries and trace the header path provenance."""
from collections import Counter
import hashlib,json,re,sys
from pathlib import Path
import abi11
from git11 import sha,read,require
HERE=Path(__file__).resolve().parent
WARNING='warning: parent "genunix" not supplied: many types will be unknown\n\n'
SDT='434797210f56c322f1d6b0d9974c0eb0d0ee62e9011b3f4e0270887a742e1f55'
TYPES=re.compile(r'^  [<\[]([0-9]+)[>\]] (.*)$',re.M)


def canonical(text,child):
    if child:
        require(text.count(WARNING)==1 and (text.startswith(WARNING) or text.endswith(WARNING)),'CTF warning')
        text=text.replace(WARNING,'')
    require('warning:' not in text and text.startswith('\n- Types '),'CTF format')
    return text


def edges(raw):
    result={int(i) for i in re.findall(r'(?:refers to |contents: |index: |type=|returns: )([0-9]+)',raw)}
    for line in re.findall(r'args: \((.*?)\)',raw):
        for v in line.split(', '):
            if v not in ('','...'):
                require(v.isdecimal(),'function argument')
                result.add(int(v))
    return result


def dictionary(text):
    matches=list(TYPES.finditer(text))
    require(matches,'no types')
    types={}
    for i,m in enumerate(matches):
        pos=int(m[1])
        require(pos not in types,'duplicate type')
        types[pos]=edges(text[m.start():matches[i+1].start() if i+1<len(matches) else len(text)])
    return types


def closure(table,roots):
    visited=set()
    todo=set(roots)
    while todo:
        n=todo.pop()
        if n in visited or n=='...':continue
        require(n in table,'unresolved CTF '+str(n))
        visited.add(n)
        todo.update(table[n]-visited)
    return visited


def actions(raw):
    return [l for l in raw.splitlines() if l.partition(' ')[0] in ('dir','link','file','hardlink')]


def headers(ev,k):
    folder=ev/'manifests11'
    a,b=[actions((folder/('system_header-'+n+'.p5m')).read_text()) for n in ('23344-0','23356-installed')]
    require(a==b and len(set(a))==len(a),'header action difference')
    package=read(ev/'private-header.json')
    sdk={'usr/include/'+n:h for h,n in (s.split('  ',1) for s in (k/'sdk.sha256').read_text().splitlines())}
    public={n:h for n,h in package.items() if n.startswith('usr/include/')}
    require(public.items()<=sdk.items() and len(public)==1445,'header digest difference')
    inputs=(k/'headers-used.txt').read_text().splitlines()
    paths=Counter('usr/include/'+n.split('/sysinc/')[1] for n in inputs if '/sysinc/' in n)
    other=set(paths)-set(public)
    require(other=={'usr/include/sys/sdt.h'} and sdk[next(iter(other))]==SDT,'sysinc origin')
    return dict(actions=Counter(l.split()[0] for l in a),suffixes=Counter(Path(n).suffix for n in package),
                public_match=len(public),k02_input_rows=len(inputs),sysinc_rows=sum(paths.values()),
                sysinc_unique=len(paths),shared_sysinc=len(paths)-len(other),non_header_package=sorted(other),
                sdt_sha256=SDT,match='file names under sysinc, not a reconstruction of all preprocessed bytes')


def compare(ev,k):
    refs=abi11.run(ev,k)
    result={'sdk':headers(ev,k),'providers':{},'runtime_abi':'UNVERIFIED'}
    parent=None
    for name in ('genunix','unix','specfs','gfx_private'):
        child=name!='genunix'
        a,b=[canonical((d/(name+'-ctf.txt')).read_text(),child) for d in (ev,k)]
        require(a==b,'different dictionary '+name)
        types=dictionary(a)
        if not child:parent=types
        if child:require(not types.keys()&parent.keys(),'conflicting child')
        table=parent|types
        signatures=refs['providers'][name]['signatures']
        roots=set()
        for row in signatures.values():
            ret,args=row['ids']
            roots.update([ret,*args])
        reached=closure(table,roots)
        result['providers'][name]=dict(types=len(types),signatures=len(signatures),
            reachable_ids=len(reached),reachable_from_parent=len(reached&parent.keys()) if child else 0,
            canonical_sha256=hashlib.sha256(a.encode()).hexdigest())
    return result


if __name__=='__main__':print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
