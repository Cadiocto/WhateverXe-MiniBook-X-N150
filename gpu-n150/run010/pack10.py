"""Export exactly the recorded branch without installing or running its binaries."""
import hashlib,json,shutil,subprocess as sp,sys
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
import git10 as g
from git10 import check
ROOT=Path(__file__).resolve().parents[2]
BRANCH='agent/oi-intel-n150-gpu'
REPO='https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150'
REVIEW='853d453fad94d4634b1ca30ee7c1f958805a6f958167052bfddc64553bbc0ccf'
OLD='GPU-RUN009-TEAM-LEAD.zip'
TL='GPU-RUN009-TEAM-LEAD-REVIEW.zip'
OUT='GPU-RUN010-TEAM-LEAD.zip'


def git(*args):
    return sp.check_output(['git',*args],cwd=ROOT)


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def write(root,name,raw):
    p=root/name
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)


def prepare(root,actions):
    root.mkdir(exist_ok=False)
    check(git('branch','--show-current').decode().strip()==BRANCH,'wrong branch')
    check(not git('status','--porcelain'),'uncommitted source')
    head=git('rev-parse','HEAD').decode().strip()
    meta=dict(repository=REPO,branch=BRANCH,head=head,tree=git('rev-parse','HEAD^{tree}').decode().strip(),
              base=g.BASE,prior_zip_sha256=g.PREVIOUS,review_sha256=REVIEW,
              changes=git('diff','--name-only',g.BASE,head).decode().splitlines(),
              latest_code=git('log','-1','--format=%H','--',*['gpu-n150/*.'+ext for ext in
                      'py sh c cpp h hpp rs'.split()]).decode().strip(),
              pins=json.loads((ROOT/'gpu-n150/ci/pins.json').read_bytes()),files={},actions=actions)
    selected=['gpu-n150','GPU-STATE.md','AGENTS.md','LICENSE.txt','.github/workflows/oi-intel-n150-gpu.yml']
    for entry in git('ls-tree','-r','-z',head,'--',*selected).decode().split('\0'):
        if not entry:continue
        row,name=entry.split('\t',1)
        mode,kind,oid=row.split()
        check(kind=='blob' and mode in ('100644','100755'),name)
        body=(ROOT/name).read_bytes()
        check(hashlib.sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==oid,name)
        write(root,name,body)
        meta['files'][name]=dict(mode=mode,blob=oid,bytes=len(body),sha256=sha(root/name))
    meta['history']=g.produce(root,meta,git,write)
    def patch(name,a,b):write(root,'changes/'+name+'.patch',git('diff','--binary','--full-index',a,b))
    patch('from-RUN009',g.BASE,head)
    for act in actions:
        patch(act['stage']+'-from-base',g.BASE,act['sha'])
        patch(act['stage']+'-to-review',act['sha'],head)
    write(root,'GIT-MANIFEST.json',(json.dumps(meta,indent=2,ensure_ascii=False)+'\n').encode())
    return meta


def pack(root,archives,received):
    actions=json.loads((ROOT/'gpu-n150/evidence/run010/actions.json').read_bytes())['runs']
    meta=prepare(root,actions)
    g.replay(root)
    def save(p,relative,digest):
        check(sha(p)==digest,str(p))
        (root/relative).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(p,root/relative)
    for name,digest in ((OLD,g.PREVIOUS),(TL,REVIEW)):
        save(received/name,'baseline/'+name,digest)
    for run in actions:
        for a in run['artifacts']:
            name=run['stage']+'-'+str(a['id'])+'.zip'
            save(archives/name,'evidence/'+name,a['digest'].removeprefix('sha256:'))
        file='jobs/'+run['stage']+'-'+str(run['job'])+'.log'
        save(archives/file,'evidence/'+file,sha(archives/file))
    start=(root/'gpu-n150/run010/README.md').read_text().replace('(../../','(').replace('(../','(gpu-n150/')
    write(root,'START-HERE.txt',(REPO+'/commit/'+meta['head']+'\n'+start).encode())
    files=sorted(p for p in root.rglob('*') if p.is_file())
    write(root,'SHA256SUMS.txt',''.join(sha(p)+'  '+p.relative_to(root).as_posix()+'\n'
                                        for p in files).encode())
    archive=root.parent/OUT
    with ZipFile(archive,'x',compression=ZIP_DEFLATED,compresslevel=7) as z:
        for p in files+[root/'SHA256SUMS.txt']:
            z.write(p,p.relative_to(root),ZIP_STORED if p.suffix=='.zip' else ZIP_DEFLATED)
    with ZipFile(archive) as z:check(z.testzip() is None,'CRC')
    print(archive,len(files),'checksums',archive.stat().st_size,sha(archive))


if __name__=='__main__':
    pack(*[Path(p).resolve() for p in sys.argv[1:]])
