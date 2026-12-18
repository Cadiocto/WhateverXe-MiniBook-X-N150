"""Combine the accepted evidence with new R9 archives and a clean Git snapshot."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import zipfile
from handoff005 import BRANCH, REPO, git, output, ref, repo, report, same, sha, unpack

sys.path.insert(0,str(repo/'gpu-n150/run009'))
import git9
from git9 import BASE,PREVIOUS


def build(root, prior, archives):
    head = ref('rev-parse','HEAD')
    same(head==ref('rev-parse','FETCH_HEAD') and ref('branch','--show-current')==BRANCH
         and not ref('status','--porcelain'),'synchronize checkout first')
    git('merge-base','--is-ancestor',BASE,head)
    same(sha(prior.read_bytes())==PREVIOUS,'accepted ZIP')
    with zipfile.ZipFile(prior) as z:
        old = json.loads(z.read('GIT-MANIFEST.json'))
        same(old['head']==BASE and z.testzip() is None,'prior snapshot')
        for path in z.namelist():
            if path.startswith(('evidence/','fixtures/','local/')):
                dest = root/path
                dest.parent.mkdir(parents=True,exist_ok=True)
                # The complete accepted ZIP was pinned above.
                z.extract(path,root)
    files = {}
    for line in ref('ls-tree','-r',head,'--','gpu-n150','GPU-STATE.md','AGENTS.md',
                    'LICENSE.txt','.github/workflows/oi-intel-n150-gpu.yml').splitlines():
        meta,path = line.split('\t')
        mode,kind,oid = meta.split()
        b = git('show',head+':'+path)
        same(kind=='blob' and b==(repo/path).read_bytes(),path)
        output(root,path,b)
        files[path] = dict(blob=oid,mode=mode,sha256=sha(b),bytes=len(b))
    changes = ref('diff','--name-only',BASE,head).splitlines()
    same(all(p.startswith('gpu-n150/') or p=='GPU-STATE.md' for p in changes),'scope')
    output(root,'changes/from-RUN008.patch',git('diff','--full-index',BASE,head))
    output(root,'changes/commits.txt',git('log','--format=%H %cI %s','--reverse',BASE+'..HEAD'))
    runs = json.loads((root/'gpu-n150/evidence/run009/actions.json').read_text())['runs']
    same(runs and all(r['status']=='completed' for r in runs),'run set')
    for run in runs:
        git('merge-base','--is-ancestor',run['sha'],head)
        stage = run['stage']
        same(json.loads(git('show',run['sha']+':gpu-n150/ci/request.json'))['stage']==stage,stage)
        unpack(root,archives,run)
        changeset = git('diff','--full-index',BASE,run['sha'])
        output(root,'changes/'+stage+'-from-base.patch',changeset)
        output(root,'changes/'+stage+'-to-review.patch',git('diff','--full-index',run['sha'],head))
    pins = json.loads((root/'gpu-n150/ci/pins.json').read_text())
    same(pins==old['pins'],'source pins')
    meta = dict(repository=REPO,branch=BRANCH,head=head,tree=ref('rev-parse','HEAD^{tree}'),
                base=BASE,checkpoint=BASE,prior_zip_sha256=PREVIOUS,changes=changes,
                latest_code=ref('log','-1','--format=%H','--','gpu-n150/run009/*.py',
                                'gpu-n150/run009/*.c','gpu-n150/run009/*.cpp','gpu-n150/run009/*.h',
                                'gpu-n150/run009/*.xkb',
                                'gpu-n150/run008/*.py','gpu-n150/run008/*.cpp','gpu-n150/run008/*.c',
                                'gpu-n150/run007/*.py',
                                'gpu-n150/run007/*.c','gpu-n150/run007/*.cpp','gpu-n150/run007/*.hpp','gpu-n150/run007/*.h','gpu-n150/run007/*.sh',
                                'gpu-n150/run006/*.py','gpu-n150/run006/*.c','gpu-n150/run006/*.h',
                                'gpu-n150/run005/*.py','gpu-n150/run004/*.py',
                                'gpu-n150/tools/*.py','gpu-n150/ci/*.py','gpu-n150/ci/*.sh'),
                pins=pins,files=files,actions=old['actions']+runs)
    meta['history']=git9.produce(root,meta,git,output)
    output(root,'GIT-MANIFEST.json',(json.dumps(meta,indent=2,ensure_ascii=False)+'\n').encode())
    output(root,'START-HERE.txt',f'''GPU-RUN009 · Поставка для независимого ревью Team Lead
Ветка {BRANCH}
Проверенная ревизия {head}
{REPO}/commit/{head}

Откройте GPU-RUN009-REPORT.html или gpu-n150/docs/GPU-RUN009-REPORT.md.
Из корня распакованного архива в Linux amd64 с Python 3.11+, Git, GCC, G++ и binutils
запустите python3 -B gpu-n150/run009/verify_delivery.py
Условия повтора и отдельные внешние входы перечислены в gpu-n150/run009/README.md.

В changes находятся изменения от принятой точки RUN008, история и разница
между проверявшимися ревизиями и комплектом. Для каждой контрольной
точки сохранён отдельный патч в changes/checkpoints. В evidence лежат распакованные
журналы и ведомости Actions. В fixtures сохранены MIT-исходники стенда с
лицензией и контрольные модели с воспроизводимыми старыми отказами.
Закрытые данные владельца, драйверы для установки и прошивки исключены.
Аппаратного допуска нет. RUN010 не начата.
'''.encode())
    report(root,head,'009')
    sums = ''.join(sha(p.read_bytes())+'  '+str(p.relative_to(root))+'\n'
                   for p in sorted(root.rglob('*')) if p.is_file())
    output(root,'SHA256SUMS.txt',sums.encode())


def main(prior, archives, dest):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        build(root,prior,archives)
        with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in sorted(root.rglob('*')):
                if p.is_file():
                    z.write(p,p.relative_to(root))
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(dest) as z:
        same(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,'ZIP')
        z.extractall(tmp)
        sp.run([sys.executable,'-B','gpu-n150/run009/verify_delivery.py'],cwd=tmp,check=True)
        print('ZIP',len(z.namelist()),dest.stat().st_size,sha(dest.read_bytes()))


if __name__=='__main__':
    main(*map(lambda x:Path(x).resolve(),sys.argv[1:]))
