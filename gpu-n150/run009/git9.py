"""Rebuild every RUN009 tree using only the GPU snapshot, patches and sibling IDs."""
from pathlib import Path
import hashlib,json,os,subprocess as sp,sys,tempfile
BASE='cb5a86a83c6feb8666a590aacd9c8377bd9d3fa3'
PREVIOUS='facd0d74df158f1699c1191b1a8223d4d8af49688f58117d5709dc057378dd58'


def check(cond,label):
    if not cond:
        raise ValueError(label)


def inside(name):
    return name=='GPU-STATE.md' or name.startswith('gpu-n150/')


def produce(root,meta,git,write):
    head=meta['head']
    commits=git('rev-list','--reverse',BASE+'..'+head).decode().splitlines()
    records=[]
    parent=BASE
    def tree(rev):
        return git('rev-parse',rev+'^{tree}').decode().strip()
    def outside(rev):
        return [s for s in git('ls-tree',rev).decode().splitlines()
                if s.split('\t',1)[1] not in ('GPU-STATE.md','gpu-n150')]
    labels=outside(BASE)
    for i,commit in enumerate(commits,1):
        check(git('show','-s','--format=%P',commit).decode().strip()==parent,'linear history')
        changed=git('diff','--name-only',parent,commit).decode().splitlines()
        check(changed and all(map(inside,changed)) and outside(commit)==labels,'snapshot scope')
        title=git('show','-s','--format=%s',commit).decode().strip()
        trigger='gpu-n150/ci/request.json'
        if trigger in changed:
            check(changed==[trigger] and '[skip ci]' not in title and
                  any(r['sha']==commit for r in meta['actions']),'request changes')
        else:
            check('GPU-STATE.md' in changed and '[skip ci]' in title,'unrecorded WIP')
        name='changes/checkpoints/%03d-%s.patch'%(i,commit[:12])
        patch=git('diff','--full-index','--binary',parent,commit)
        write(root,name,patch)
        records.append(dict(commit=commit,parent=parent,tree=tree(commit),patch=name,files=changed,
                            title=title,sha256=hashlib.sha256(patch).hexdigest()))
        parent=commit
    check(parent==head,'history tip')
    return dict(siblings=labels,base_tree=tree(BASE),checkpoints=records)


def replay(root):
    root=root.resolve()
    data=json.loads((root/'GIT-MANIFEST.json').read_text())
    check(data['base']==BASE and data['prior_zip_sha256']==PREVIOUS,'accepted checkpoint')
    proof=data['history']
    commits=proof['checkpoints']
    with tempfile.TemporaryDirectory() as folder:
        env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
        def run(*args,content=None):
            return sp.check_output(['git',*args],cwd=folder,input=content,env=env).decode().strip()
        run('init','--quiet','--object-format=sha1')
        entries=[]
        for path,r in data['files'].items():
            if not inside(path):continue
            check('..' not in Path(path).parts and r['mode'] in ('100644','100755'),path)
            oid=run('hash-object','-w','--stdin',content=(root/path).read_bytes())
            check(oid==r['blob'],path)
            entries.append(r['mode']+' '+oid+'\t'+path+'\n')
        run('update-index','--index-info',content=''.join(entries).encode())

        def expect(tree):
            subset=run('write-tree')
            top=run('ls-tree',subset).splitlines()
            check({s.split('\t')[1] for s in top}=={'GPU-STATE.md','gpu-n150'},'out of scope')
            rows=proof['siblings']+top
            full=run('mktree','--missing',content=('\n'.join(rows)+'\n').encode())
            check(full==tree,'Git tree '+tree)
            return subset
        def apply(name,reverse=False):
            run('apply','--cached','--whitespace=error',*(['--reverse'] if reverse else []),str(root/name))
        expect(data['tree'])
        aggregate='changes/from-RUN008.patch'
        apply(aggregate,True)
        base=expect(proof['base_tree'])
        parent=BASE
        trees={}
        for rec in commits:
            check(parent==rec['parent'] and hashlib.sha256((root/rec['patch']).read_bytes()).hexdigest()
                  ==rec['sha256'],'patch identity')
            before=run('write-tree')
            apply(rec['patch'])
            check(run('diff','--cached','--name-only',before).splitlines()==rec['files'],'file delta')
            expect(rec['tree'])
            parent=rec['commit']
            trees[parent]=rec['tree']
        check(parent==data['head'] and trees[parent]==data['tree'],'chain head')
        run('read-tree',base)
        apply(aggregate)
        expect(data['tree'])
        runs=[r for r in data['actions'] if r['stage'].startswith('R9-')]
        for r in runs:
            run('read-tree',base)
            apply('changes/'+r['stage']+'-from-base.patch')
            expect(trees[r['sha']])
            req=json.loads(run('show',':gpu-n150/ci/request.json'))
            check(req['stage']==r['stage'] and req['scope']=='UNIFIED','request snapshot')
            apply('changes/'+r['stage']+'-to-review.patch')
            expect(data['tree'])
        count=len(commits)+1+2*len(runs)
        check(len(list((root/'changes').rglob('*.patch')))==count,'patch inventory')
        print('Git tree replay',len(commits),'commits',count,'patches and reverse aggregate OK')


if __name__=='__main__':
    replay(Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd())
