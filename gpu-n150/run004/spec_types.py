"""Cross-check functions with the actual parent in each release/VM CTF pair."""
import argparse
import json
from pathlib import Path
import re
from abi import check


def types(parent,child):
    index={}
    for text in (parent,child):
        for line in text.splitlines():
            item=re.match(r'^  [<\[]([0-9]+)[>\]] (.*)$',line)
            if item:
                nr=int(item[1])
                check(index.setdefault(nr,item[2])==item[2],'type collision')
    return index


def chain(index,nr):
    seen=set()
    steps=[]
    while nr not in seen:
        seen.add(nr)
        check(nr in index,'unknown parent type')
        definition=index[nr]
        link=re.fullmatch(r'(.+) refers to (\d+)',definition)
        if not link:
            return steps+[definition]
        steps.append(link[1])
        nr=int(link[2])
    raise ValueError('type loop')


def signatures(parent,child,fn):
    index=types(parent,child)
    result={}
    for name in ('makespecvp','specfind'):
        matches=re.findall(r'\b'+name+r' \(\d+\) returns: (\d+) args: \((\d+), (\d+)\)',fn)
        check(len(matches)==1,'missing or ambiguous '+name)
        ret,device,kind=map(lambda n:chain(index,int(n)),matches[0])
        check(ret[0]=='struct vnode *' and len(ret)==2 and ret[1].startswith('struct vnode ('),'vnode pointer')
        check(device==['typedef dev_t','typedef ulong_t','unsigned long encoding=0x0 offset=0 bits=64'],'dev_t')
        check(kind==['typedef vtype_t','enum vtype'],'vtype_t')
        result[name]=dict(returns=ret,device=device,kind=kind)
    return result


def compare(vm,release):
    results={}
    for name,src,d in [('VM',vm,release/'boot-ref'),('N4',release,release)]:
        hashes={Path(k).name:v for k,v in (s.split('\t') for s in (src/'providers.tsv').read_text().splitlines())}
        facts=json.loads((d/'sdk-proof.json').read_text())
        for k,x in facts.items():
            check(hashes[k]==x['sha256'],'wrong '+name+' '+k)
        parent=(src/'genunix-ctf.txt').read_text()
        child=(d/'specfs-parent-types.txt').read_text()
        fn=(d/'specfs-functions.txt').read_text()
        results[name]=signatures(parent,child,fn)
    return results


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('vm',type=Path)
    p.add_argument('release',type=Path)
    args=p.parse_args()
    print(json.dumps(compare(args.vm,args.release),indent=2,sort_keys=True))
