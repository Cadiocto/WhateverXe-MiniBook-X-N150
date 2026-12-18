"""Build and replay a single review ZIP. Pass artifact directory, pinned port, output.
The artifact directory contains STAGE-ID.zip originals, not unpacked snapshots.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import zipfile
from datetime import datetime
from html import escape
from lxml import html

repo = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(repo/'gpu-n150/run005'))
from compare import same
from isolate import UNIT, REL, SOURCE, ALIASES
BASE = '34f65383d784c860b04c389b7b77733ef8946b94'
CHECKPOINT = '452f5fcd796dec7a99fcf3d8b945c07fa8d99bdf'
BEFORE = 'b5e027d4d7574bc55bdca654b8b0613773ecca83'
BRANCH = 'agent/oi-intel-n150-gpu'
REPO = 'https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150'


def git(*args):
    return sp.check_output(['git',*args],cwd=repo)


def ref(*args):
    return git(*args).decode().strip()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def output(root, path, data):
    dest = root/path
    same(not dest.exists() and not Path(path).is_absolute() and '..' not in Path(path).parts
         and not chr(92) in path,'invalid path '+path)
    same(not path.lower().endswith(('.o','.elf','.bin','.zip','.img','.so','.key','.qcow2')) and
         not data.startswith(b'\x7fELF') and not re.search(
            rb'-----BEGIN [A-Z ]*PRIVATE KEY|gh[sop]_[A-Za-z0-9]{28,}|github_pat_[A-Za-z0-9_]{30,}',data),
         'excluded payload '+path)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)


def unpack(root,folder,run):
    for art in run['artifacts']:
        key = run['stage']+'-'+str(art['id'])
        z = folder/(key+'.zip')
        same(z.stat().st_size==art['size_in_bytes'] and
             'sha256:'+sha(z.read_bytes())==art['digest'],key)
        with zipfile.ZipFile(z) as ar:
            names = ar.namelist()
            same(len(set(names))==len(names)==art['n']+1 and ar.testzip() is None,key)
            for name in names:
                raw = ar.read(name)
                matches = re.findall(rb'GPU-RUN004-CHUWI-([0-9]{8}-[0-9]{6})',raw)
                if matches:
                    same(name=='guest.log' and len(matches)==1,'unexpected private input')
                    # The prior read-only tool prints the name of its disposable VM fixture.
                    timeline = dict(l.split('\t',1) for l in ar.read('timeline.tsv').decode().splitlines())
                    marker = datetime.strptime(matches[0].decode(),'%Y%m%d-%H%M%S').strftime('%Y-%m-%dT%H:%M:%SZ')
                    same(timeline['reader']<=marker<=timeline['reader-ctf'],'guest-local reader')
                output(root,'evidence/'+key+'/'+name,raw)


def report(root,head,edition='005'):
    same(edition in ('005','006','007','008','009'),'report edition')
    src = root/f'gpu-n150/docs/GPU-RUN{edition}-REPORT.md'
    body = sp.check_output(['pandoc','-f','gfm-tex_math_dollars','-t','html5','--wrap=none',src]).decode()
    tree = html.fragment_fromstring(body,create_parent='article')
    for el in tree.xpath('.//a[@href]'):
        path = el.get('href')
        if not path.startswith(('https://','#')):
            p = (src.parent/path.split('#')[0]).resolve()
            same(p.exists(),'broken link '+str(p))
            el.set('href',str(p.relative_to(root)))
    body = html.tostring(tree,encoding='unicode')
    css = '''body{margin:0 auto;padding:32px 5%;max-width:1100px;color:#162738;background:#f8fbfc;
font:17px/1.58 system-ui,sans-serif}h1,h2{line-height:1.25;color:#103653}h2{margin-top:2em}
nav,header{display:flex;flex-wrap:wrap;gap:14px}header{background:#113751;color:white;padding:18px}
nav{margin:16px 0 42px}a{color:#00666d;text-underline-offset:.18em}td,th{padding:10px 12px;
text-align:left;vertical-align:top;border-bottom:1px solid #c9dade}th{background:#dcebed}
table{width:100%;border-collapse:collapse;background:white}code,td,header{overflow-wrap:anywhere}
code{font:0.91em monospace}pre{overflow:auto}strong{color:#842f16} @media print{body{font-size:11pt}
a{color:inherit}tr{break-inside:avoid}h2{break-after:avoid}}'''
    doc = f'''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport"
content="width=device-width,initial-scale=1"><title>GPU-RUN{edition} · Инженерное ревью</title>
<style>{css}</style><header>OPENINDIANA / N150 · GPU-RUN{edition} · {escape(head)}</header>
<nav><a href="GPU-STATE.md">Состояние</a><a href="gpu-n150/GPU-ROADMAP.md">Дорожная карта</a>
<a href="gpu-n150/run{edition}/README.md">Воспроизведение</a><a href="GIT-MANIFEST.json">Манифест</a>
<a href="SHA256SUMS.txt">SHA-256</a></nav>{body}</html>'''
    output(root,f'GPU-RUN{edition}-REPORT.html',doc.encode())


def build(root,folder,port,actions):
    head = ref('rev-parse','HEAD')
    same(head==ref('rev-parse','FETCH_HEAD') and ref('branch','--show-current')==BRANCH and
         not ref('status','--porcelain'),'synchronize checkout first')
    git('merge-base','--is-ancestor',CHECKPOINT,head)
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
    for base,key in [(BASE,'RUN004'),(CHECKPOINT,'checkpoint')]:
        output(root,'changes/from-'+key+'.patch',git('diff','--full-index',base,head))
    output(root,'changes/commits.txt',git('log','--format=%H %cI %s','--reverse',BASE+'..HEAD'))
    for rev,key in [(BASE,'run004'),(BEFORE,'pre-reservation')]:
        for name in ('safety.py','test_safety.py'):
            p = 'gpu-n150/run004/'+name
            output(root,'fixtures/'+key+'/'+p,git('show',rev+':'+p))
    p = 'gpu-n150/run005/test_resources.py'
    output(root,'fixtures/pre-reservation/'+p,git('show',BEFORE+':'+p))
    for p,digest in [(UNIT,SOURCE),(REL/'i915n.aliases',ALIASES)]:
        raw = (port/p).read_bytes()
        same(sha(raw)==digest and b'SPDX-License-Identifier: MIT' in raw,str(p))
        output(root,'fixtures/port/'+str(p),raw)
    for run in actions:
        unpack(root,folder,run)
    license_file, = (root/'evidence/R4-R03-17205613987/generated').rglob('LICENSE.i915n')
    output(root,'fixtures/port/LICENSE.i915n',license_file.read_bytes())
    pins = json.loads((root/'gpu-n150/ci/pins.json').read_text())
    meta = dict(repository=REPO,branch=BRANCH,head=head,tree=ref('rev-parse','HEAD^{tree}'),
                base=BASE,checkpoint=CHECKPOINT,pre_reservation=BEFORE,changes=changes,
                latest_code=ref('log','-1','--format=%H','--','gpu-n150/run005/*.py',
                                'gpu-n150/run004/*.py','gpu-n150/tools/*.py','gpu-n150/ci/*.py'),
                pins=pins,files=files,actions=actions)
    output(root,'GIT-MANIFEST.json',(json.dumps(meta,indent=2,ensure_ascii=False)+'\n').encode())
    output(root,'START-HERE.txt',f'''GPU-RUN005 · Независимое ревью Team Lead
Ветка {BRANCH}
Проверенная ревизия {head}
{REPO}/commit/{head}

Откройте GPU-RUN005-REPORT.html или gpu-n150/docs/GPU-RUN005-REPORT.md.
Из корня распакованного архива в Linux amd64 с Python 3.11+, GCC и binutils
запустите python3 -B gpu-n150/run005/verify_delivery.py
Алгоритм и границы результата описаны в gpu-n150/run005/README.md.

В fixtures/port находятся два фиксированных MIT-файла illumos-drm
{pins['drm']}, лицензия рядом. Только для стенда.
В evidence распакованы архивы CI. Суммы архивов в GIT-MANIFEST.json.
Исходные данные владельца, драйверы для установки и прошивки исключены.
Аппаратные испытания запрещены. RUN006 не начата.
'''.encode())
    report(root,head)
    sums = ''.join(sha(p.read_bytes())+'  '+str(p.relative_to(root))+'\n'
                   for p in sorted(root.rglob('*')) if p.is_file())
    output(root,'SHA256SUMS.txt',sums.encode())


def main(archives,port,dest):
    old = json.loads(git('show','HEAD:gpu-n150/evidence/run004/actions.json'))
    runs = [r for r in old['references']+old['runs'] if r['stage'] in
            ('A0-R06','A1-R02','N4-R01','R4-R03')]
    runs += json.loads(git('show','HEAD:gpu-n150/evidence/run005/actions.json'))['runs']
    same(len(runs)>4 and all(r['status']=='completed' for r in runs),'run set')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        build(root,archives,port,runs)
        with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in sorted(root.rglob('*')):
                if p.is_file():
                    z.write(p,p.relative_to(root))
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(dest) as z:
        same(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,'ZIP')
        z.extractall(tmp)
        sp.run([sys.executable,'-B','gpu-n150/run005/verify_delivery.py'],cwd=tmp,check=True)
        print('ZIP',len(z.namelist()),dest.stat().st_size,sha(dest.read_bytes()))


if __name__=='__main__':
    main(*map(lambda x:Path(x).resolve(),sys.argv[1:]))
