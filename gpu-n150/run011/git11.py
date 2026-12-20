"""Prove scope, linear history and all trees, with no network or other project checkout."""
from pathlib import Path
import hashlib,json,os,subprocess as sp,sys,tempfile
BASE='f57833f16c2c63b76f9427a2734d5efa35f1dea2'
BASE_TREE='ff705de23c741f4f39b2029c81f1ffb74412ed2e'
PRIOR='e820cefab40ab43511dbc82511cfe24d5d742268c708e4872b65d7b940c038d1'
ASSIGNMENT='2bc94d8fb7c7b9cc2d9d9b1e2e2937fb91357972de61c8797066177ff5a93ff1'
BRANCH='agent/oi-intel-n150-gpu'
REPO='Cadiocto/WhateverXe-MiniBook-X-N150'
REQ='gpu-n150/ci/request.json'
REPORT='gpu-n150/evidence/run011/actions.json'
DELTA='changes/from-RUN010.patch'
MANIFEST='GIT-MANIFEST.json'
HISTORY='history/GPU-RUN010-TEAM-LEAD.zip'
TL='history/GPU-RUN011-TEAM-LEAD-FINAL.zip'


def require(test,reason):
    if not test:raise ValueError(reason)


def inside(name):
    return name=='GPU-STATE.md' or name.startswith('gpu-n150/')


def sha(path):
    # Also used inside the Hipster guest by its default Python 3.9.
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            digest.update(chunk)
    return digest.hexdigest()


def read(path):return json.loads(path.read_bytes())


def oid(b,kind='blob'):
    return hashlib.sha1(f'{kind} {len(b)}\0'.encode()+b).hexdigest()


def snapshot(name,b,mode):
    require(mode in ('100644','100755') and '..' not in Path(name).parts and
            not Path(name).is_absolute() and str(Path(name))==name,'file '+name)
    return dict(blob=oid(b),mode=mode,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def create(source,prior,out,*,spec=None):
    if spec is None:spec=sys.modules[__name__]
    BASE,BASE_TREE,PRIOR,ASSIGNMENT=spec.BASE,spec.BASE_TREE,spec.PRIOR,spec.ASSIGNMENT
    base=read(prior/MANIFEST)
    def git(*args):return sp.check_output(['git',*args],cwd=source)
    require(not git('status','--porcelain') and git('branch','--show-current').decode().strip()==BRANCH,'worktree')
    head=git('rev-parse','HEAD').decode().strip()
    actions=read(source/spec.REPORT)
    data=dict(repository=REPO,branch=BRANCH,base=BASE,prior_zip_sha256=PRIOR,review_sha256=ASSIGNMENT,
              head=head,files={},actions=actions,history=dict(siblings=base['history']['siblings'],
              base_tree=BASE_TREE,checkpoints=[]))
    for line in git('ls-files','-s').decode().splitlines():
        attr,n=line.split('\t')
        mode,digest,stage=attr.split()
        # Keep the accepted selection of non-GPU reference files. Sibling
        # trees, including all excluded paths, are verified on each replay.
        if not inside(n) and n not in base['files']:continue
        b=(source/n).read_bytes()
        row=snapshot(n,b,mode)
        require(stage=='0' and digest==row['blob'],'worktree content')
        dest=out/n
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(b)
        dest.chmod(int(mode[-3:],8))
        data['files'][n]=row
    def patch(a,b,n):
        dest=out/n
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(git('diff','--no-renames','--binary','--full-index',a,b))
        return sha(dest)
    def delta(a,b):
        return git('diff','--no-renames','--name-only',a,b).decode().splitlines()
    parent=BASE
    for i,commit in enumerate(git('rev-list','--reverse',BASE+'..'+head).decode().splitlines(),1):
        body=git('cat-file','commit',commit).decode()
        tree=body.splitlines()[0].split()[1]
        name='changes/checkpoints/%03d-%s.patch'%(i,commit[:12])
        row=dict(parent=parent,commit=commit,body=body,title=body.split('\n\n',1)[1].splitlines()[0],
                 tree=tree,patch=name,sha256=patch(parent,commit,name),files=delta(parent,commit))
        data['history']['checkpoints'].append(row)
        parent=commit
    data['tree']=data['history']['checkpoints'][-1]['tree']
    data['changes']=delta(BASE,head)
    data['latest_code']=git('log','-1','--format=%H','--','*.py','*.sh','*.c','*.h','*.rs').decode().strip()
    patch(BASE,head,spec.DELTA)
    for r in actions:
        patch(BASE,r['sha'],'changes/'+r['stage']+'-from-base.patch')
        patch(r['sha'],head,'changes/'+r['stage']+'-to-review.patch')
    (out/MANIFEST).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    return data


def replay(root,prior,*,spec=None):
    if spec is None:spec=sys.modules[__name__]
    BASE,BASE_TREE,PRIOR,ASSIGNMENT=spec.BASE,spec.BASE_TREE,spec.PRIOR,spec.ASSIGNMENT
    root=root.resolve()
    data=read(root/MANIFEST)
    accepted=read(prior/MANIFEST)
    require((data['base'],data['repository'],data['branch'],data['prior_zip_sha256'],data['review_sha256'])
            ==(BASE,REPO,BRANCH,PRIOR,ASSIGNMENT),'assignment')
    history=data['history']
    require(accepted['head']==BASE and history['base_tree']==accepted['tree']==BASE_TREE and
            history['siblings']==accepted['history']['siblings'],'accepted tree')
    other=lambda m:{k:v for k,v in m['files'].items() if not inside(k)}
    require(other(accepted)==other(data),'reference files changed')
    committed={k for k in data['files'] if inside(k)}
    require(committed=={'GPU-STATE.md'}|{str(p.relative_to(root)) for p in (root/'gpu-n150').rglob('*')
            if p.is_file()},'GPU snapshot')
    for k,row in data['files'].items():require(row==snapshot(k,(root/k).read_bytes(),row['mode']),k)
    actions=read(root/spec.REPORT)
    require(data['actions']==actions and len(set(a['id'] for a in actions))==len(actions),'Actions')
    with tempfile.TemporaryDirectory() as work:
        env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
        def run(*a,stdin=None):
            return sp.check_output(['git',*a],input=stdin,env=env,cwd=work).decode().strip()
        run('init','--quiet','--object-format=sha1')
        index=[]
        for n,r in sorted(accepted['files'].items()):
            if not inside(n):continue
            key=run('hash-object','-w','--stdin',stdin=(prior/n).read_bytes())
            require(key==r['blob'],n)
            index.append(r['mode']+' '+key+'\t'+n+'\n')
        run('update-index','--index-info',stdin=''.join(index).encode())
        def check_tree(expected):
            tree=run('write-tree')
            roots=run('ls-tree',tree).splitlines()
            require({line.split('\t')[1] for line in roots}=={'GPU-STATE.md','gpu-n150'},'outside project')
            full='\n'.join(history['siblings']+roots)+'\n'
            require(run('mktree','--missing',stdin=full.encode())==expected,'tree '+expected)
            return tree
        def apply(name,reverse=False):
            # One MIT source ends with a blank line. Keep upstream bytes, check every resulting object.
            run('apply','--cached','--whitespace=nowarn',*(['--reverse'] if reverse else []),str(root/name))
        base=check_tree(BASE_TREE)
        commits=history['checkpoints']
        previous=BASE
        triggers=[]
        trees={}
        for i,r in enumerate(commits,1):
            title=r['title']
            body=r['body']
            require(r['parent']==previous and body.startswith('tree '+r['tree']+'\nparent '+previous+'\nauthor ')
                    and oid(body.encode(),'commit')==r['commit'] and
                    body.split('\n\n',1)[1].splitlines()[0]==title,'commit identity')
            name='changes/checkpoints/%03d-%s.patch'%(i,r['commit'][:12])
            require(name==r['patch'] and sha(root/name)==r['sha256'],'patch')
            before=run('write-tree')
            apply(name)
            files=run('diff','--cached','--no-renames','--name-only',before).splitlines()
            require(files==r['files'] and all(map(inside,files)),'scope')
            if REQ in files:
                require(files==[REQ] and '[skip ci]' not in title,'trigger boundary')
                triggers.append(r['commit'])
                require(len(triggers)<=len(actions),"unfinished job or missing evidence")
                require(json.loads(run('show',':'+REQ))['stage']==actions[len(triggers)-1]['stage'],'request')
            else:
                require('GPU-STATE.md' in files and title.endswith('[skip ci]'),'progress')
            check_tree(r['tree'])
            previous=r['commit']
            trees[previous]=r['tree']
        require(previous==data['head'] and trees[previous]==data['tree'] and
                triggers==[a['sha'] for a in actions],'final head or job history')
        require(data['changes']==run('diff','--cached','--no-renames','--name-only',base).splitlines(),'changes')
        entries=[l.split() for l in run('ls-files','-s').splitlines()]
        require({row[3]:(row[0],row[1]) for row in entries}==
                {k:(r['mode'],r['blob']) for k,r in data['files'].items() if inside(k)},'index')
        apply(spec.DELTA,True)
        check_tree(BASE_TREE)
        apply(spec.DELTA)
        check_tree(data['tree'])
        for r in actions:
            run('read-tree',base)
            apply('changes/'+r['stage']+'-from-base.patch')
            check_tree(trees[r['sha']])
            apply('changes/'+r['stage']+'-to-review.patch')
            check_tree(data['tree'])
    count=1+len(commits)+2*len(actions)
    require(len(list((root/'changes').rglob('*.patch')))==count,'patch inventory')
    print('Git',data['head'],len(data['files']),'files',len(commits),'commits',count,'patches',
          len(data['changes']),'changed paths, forward and reverse OK',flush=True)
    return data
