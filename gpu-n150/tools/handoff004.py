"""Build one offline review ZIP from a clean Git snapshot and exact CI artifacts.

Needs Python 3.11+, lxml, pandoc, GNU coreutils, GCC, Git and a writable temporary
directory. Supply original ZIPs named STAGE-ID.zip in the two input directories.
Run from a checkout with FETCH_HEAD pointing to the verified GPU branch.
"""
from pathlib import Path
import re, json, zipfile, subprocess as sp, hashlib, posixpath, tempfile, os, sys
from lxml import html
from datetime import datetime
if not __debug__:
    raise RuntimeError('Requires assertion checks')
R=Path(__file__).resolve().parents[2]
if len(sys.argv)!=4:
    sys.exit('handoff004.py RUN003_ARTIFACT_DIR RUN004_ARTIFACT_DIR EMPTY_OUTPUT_DIR')
prev,D,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True)
base='https://github.com/Cadiocto/WhateverXe-MiniBook-X-N150'
branch='agent/oi-intel-n150-gpu'
def git(*a):
    return sp.check_output(['git',*a],cwd=R)
def gs(*a):
    return git(*a).decode().strip()
def sha(b):
    return hashlib.sha256(b).hexdigest()
rev=gs('rev-parse','HEAD')
assert rev==gs('rev-parse','FETCH_HEAD')
assert not gs('status','--porcelain')
assert gs('branch','--show-current')==branch
index=json.loads(git('show','HEAD:gpu-n150/evidence/run004/actions.json'))
runs=index['references']+index['runs']
assert runs and all(r['status']=='completed' for r in runs)
ci='.github/workflows/oi-intel-n150-gpu.yml'
items,files=[],{}
def allowed(p):
    return p.startswith('gpu-n150/') or p in ['GPU-STATE.md',ci]
changed=gs('diff','--name-only','799b779f65cf116685416868b4538616588c8b72',rev).splitlines()
assert all(allowed(p) for p in changed)
paths=gs('ls-tree','-r','--name-only',rev,'--','gpu-n150','GPU-STATE.md','AGENTS.md',ci).splitlines()
for p in paths:
    b=git('show','FETCH_HEAD:'+p)
    assert b==(R/p).read_bytes()
    assert not p.lower().endswith(('.zip','.img','.bin','.elf','.o','.so','.key'))
    assert not b.startswith(b'\x7fELF')
    files[p]=b
    items.append(dict(path=p,sha256=sha(b),blob_id=gs('rev-parse',rev+':'+p),bytes=len(b),url=f'{base}/blob/{rev}/{p}'))
last=runs[-1]
assert last['stage']=='R4-R03' and last['id']==50250384606 and last['conclusion']=='success'
assert {a['id'] for a in last['artifacts']}=={17205613987,17205474411}
source=gs('log','-1','--format=%H','--',ci,'gpu-n150/ci',':(exclude)gpu-n150/ci/request.json')
offline=gs("log","-1","--format=%H","--","gpu-n150/tools","gpu-n150/run004",":(exclude)**/*.md")
manifest=dict(last_offline_source=offline,branch=branch,repository=base,head=rev,tree=gs('rev-parse','HEAD^{tree}'),last_ci_code=source,build_commit=last['sha'],pins=json.loads(files['gpu-n150/ci/pins.json']),changes=changed,files=items,actions=runs)
files['GIT-MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
files['evidence/commits.txt']=git('log','--reverse','--format=%H %cI %s','799b779f..HEAD')
total=0
for r in runs:
    for a in r['artifacts']:
        key=r['stage']+'-'+str(a['id'])
        z=(prev if r['stage'].startswith('A') else D)/(key+'.zip')
        assert z.is_file() and z.stat().st_size==a['size_in_bytes'],z
        assert 'sha256:'+sha(z.read_bytes())==a['digest']
        with zipfile.ZipFile(z) as ar:
            assert ar.testzip() is None and len(set(ar.namelist()))==len(ar.namelist())
            names=[line.split('  ',1)[1] for line in ar.read('SHA256SUMS.txt').decode().splitlines()]
            assert len(names)==len(set(names))==a['n']
            assert set(names)==set(ar.namelist())-{'SHA256SUMS.txt'}
            summ=json.loads(ar.read('manifest.json'))
            if 'REF' in summ:
                assert summ['REF']=='refs/heads/'+branch
                assert summ['request']['stage']==r['stage']
            else:
                assert summ['stage']==r['stage']
            assert summ.get('SHA',summ.get('sha'))==r['sha']
            assert str(summ.get('RUN_ID',summ.get('run')))==str(r['id'])
            assert int(summ.get('RUN_ATTEMPT',summ.get('attempt')))==r['attempt']
            for info in ar.infolist():
                n=info.filename
                assert ".." not in n.split("/") and not n.startswith("/") and chr(92) not in n
                b=ar.read(n)
                assert not b.startswith(b'\x7fELF') and not re.search(rb'-----BEGIN [A-Z ]*PRIVATE KEY|gh[sop]_[A-Za-z0-9]{28,}|github_pat_[A-Za-z0-9_]{30,}',b),n
                files['evidence/'+key+'/'+n]=b
                total+=len(b)
files['evidence/README.txt']=("Каждый каталог вида A0-R06-ID или N4-R01-ID содержит распакованный оригинал GitHub Actions. Внутри каждого каталога проверьте sha256sum --strict -c SHA256SUMS.txt. Общий манифест архива передачи также охватывает эти файлы. SHA-256 самих ZIP в GitHub проверены до распаковки. Их ссылки и сроки приведены в gpu-n150/docs/RUN004-BUILDS.md. Идентификаторы попыток и результаты находятся в GIT-MANIFEST.json.\n").encode()
order=['GPU-RUN004-REPORT','RUN004-TARGET-ABI','RUN004-ADLN','RUN004-MEMORY','RUN004-FRAMEBUFFER','RUN004-WITHDRAW','RUN004-BUILDS','GPU-RUN005-PLAN','GPU-STATE','GPU-BUILD-HISTORY','GPU-KNOWN-ISSUES','GPU-HARDWARE-TESTS','GPU-ROADMAP','GPU-CHANGELOG']
md=[next(p for p in paths if p.endswith('/'+x+'.md') or p==x+'.md') for x in order]
md+=[p for p in paths if p.endswith('.md') and p not in md]
assert sum(p.startswith('gpu-n150/docs/') for p in md)>=19
ids={p:'doc'+str(i) for i,p in enumerate(md,1)}
nav=[]
content=[]
for i,p in enumerate(md,1):
    doc=sp.check_output(['pandoc','--no-highlight','-f','gfm-tex_math_dollars','-t','html5','--wrap=none'],input=files[p]).decode()
    def link(m):
        u=m[1]
        if u.startswith(('https://','http://','mailto:')):
            return m[0]
        dest=posixpath.normpath(posixpath.join(posixpath.dirname(p),u.split('#')[0]))
        if dest in ids:
            return 'href="#'+ids[dest]+'"'
        if any(f.startswith(dest.rstrip('/')+'/') for f in files):
            return 'href="'+base+'/tree/'+rev+'/'+dest+'"'
        if dest not in files:
            raise ValueError((p,dest))
        return 'href="'+dest+'"'
    doc=re.sub(r'href="([^"]+)"',link,doc)
    doc=re.sub(r' id="[^"]+"','',doc)
    doc=doc.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>')
    title=Path(p).stem.replace('_',' ')
    if i<=len(order):
        title=['Заключение','Сопоставление ABI','Матрица ADL-N','Память и синхронизация','Защита экрана','Ожидание Rust','Сборки и проверка','Предложение RUN005','Восстановление состояния','История сборок','Риски','Испытания','Дорожная карта','Что изменилось'][i-1]
    if title=='AGENTS':title=p
    nav.append(f'<a href="#{ids[p]}"><b>{i:02}</b> {title}</a>')
    content.append(f'<section id="{ids[p]}"><div class="bar"><span>{i:02} / {len(md)}</span><a href="{base}/blob/{rev}/{p}">{p} ↗</a></div>{doc}<a class="top" href="#start">↑ К оглавлению</a></section>')
css="""*{box-sizing:border-box}body{margin:0;color:#142e40;background:#f4f6f7;font:16px/1.58 system-ui,sans-serif}
main{max-width:1380px;margin:auto;padding:24px}header{background:#102c40;color:#fff;padding:36px 42px;border-radius:12px}
h1,h2,h3{line-height:1.2;letter-spacing:-.02em}h1{font-size:clamp(26px,3vw,39px);margin:18px 0 22px}h2{font-size:24px;margin-top:1.6em}
header h1{font-size:clamp(30px,4vw,47px);max-width:900px}header p{max-width:900px;color:#dbe7f1}
a{color:#00679d;text-underline-offset:.18em;overflow-wrap:anywhere}header a,header .label{color:#86e5ce}
.label,.bar{font-size:13px;font-weight:650;letter-spacing:.045em}
nav{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px 34px;margin:26px 0 8px}nav a{border-top:1px solid #416075;padding:9px 0;text-decoration:none;color:#fff}nav b{color:#86e5ce;margin-right:15px}a:hover{text-decoration:underline}
section{margin-top:22px;background:#fff;border:1px solid #d5dfe6;padding:32px 40px;border-radius:12px;overflow-wrap:anywhere}
.bar{display:flex;align-items:center;gap:14px;color:#167566}.bar a,.top{font-size:13px}li{margin:7px 0}
code,pre{font: .91em/1.6 ui-monospace,monospace;background:#edf3f7;padding:2px 4px}header code{background:transparent}
pre{padding:16px;white-space:pre-wrap;word-break:break-word}pre code{padding:0}summary{cursor:pointer;color:#00679d;font-weight:bold}
.scroll{overflow:auto;margin:20px 0}table{width:100%;border-collapse:collapse;min-width:730px;font-size:14px;line-height:1.52}
td,th{border-bottom:1px solid #d5dfe6;text-align:left;vertical-align:top;padding:12px}
td:first-child{min-width:150px;font-weight:600}th{background:#163b50;color:white}tr:nth-child(even){background:#f4f8fa}
#SOURCE_AUDIT table:has(th:nth-child(5)) td:nth-child(2){min-width:210px}
@media(max-width:750px){main{padding:7px}section,header{padding:20px 15px}nav{grid-template-columns:1fr}body{font-size:15px}.bar{display:block}}
@media print{body{font-size:10pt}section,main,header{border:0;padding:0;background:#fff}header,header p,header a,header .label,th{color:#111}nav,.top{display:none}section{break-before:page}.scroll{overflow:visible}table{min-width:0;font-size:8pt}td,th{padding:4px}td:first-child{min-width:0}tr{break-inside:avoid}h2,h3{break-after:avoid}}"""
status='READY FOR INDEPENDENT TEAM LEAD REVIEW · TARGET RUNTIME ABI UNVERIFIED'
page=f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>OI-Intel-N150 · GPU-RUN004</title><style>{css}pre,td,code{{overflow-wrap:anywhere}}table{{font-variant-numeric:tabular-nums}}.scroll{{overflow-x:auto}}</style></head>
<body><main id="start"><header><div class="label">OPENINDIANA • INTEL N150 • GPU-RUN004</div><h1>Совместимость ядра и подготовка ADL-N</h1><p>{status}</p>
<p>Контрольная точка <a href="{base}/commit/{rev}">{rev}</a><br>Запусков RUN004 в журнале {len(index["runs"])}. Модули не загружались.</p><nav>{''.join(nav)}</nav></header>{''.join(content)}</main></body></html>'''
tree=html.fromstring(page)
assert not tree.xpath('//script|//img|//link|//iframe')
for href in tree.xpath('//a/@href'):
    if href.startswith('#'):
        assert tree.get_element_by_id(href[1:]) is not None
files['GPU-RUN004-REPORT.html']=page.encode()
files['START-HERE.txt']=f'''OI-Intel-N150 · GPU-RUN004 · передача Team Lead
{status}
TARGET RUNTIME ABI UNVERIFIED. Модули не загружались. Установка на оборудование запрещена. RUN005 не начата.

1. Открыть локальный GPU-RUN004-REPORT.html или gpu-n150/docs/GPU-RUN004-REPORT.md.
2. Для продолжения читать GPU-STATE.md, gpu-n150/AGENTS.md и указанные в них документы.
3. Сверить GIT-MANIFEST.json и журнал gpu-n150/docs/RUN004-BUILDS.md с Actions.
4. После распаковки выполнить в корне sha256sum --strict -c SHA256SUMS.txt.
5. Ссылки на оригинальные доказательства и сроки находятся в gpu-n150/docs/RUN004-BUILDS.md.

Ветка {base}/tree/{branch}
HEAD {rev}
Последнее изменение скриптов или workflow {source}
Последний код автономной проверки или упаковки {offline}
Сборочный коммит {last['sha']}
Последний запуск {base}/actions/runs/{last['id']}

Следующее действие
Независимо проверить выводы о происхождении ядра, границах владения памятью и отказе до побочных эффектов. Решение по RUN005 принимает Team Lead.
'''.encode()
files['SHA256SUMS.txt']=''.join(f'{sha(b)}  {p}\n' for p,b in sorted(files.items())).encode()
zname=out/'GPU-RUN004-TEAM-LEAD.zip'
assert not zname.exists()
# The collector also runs in the isolated VM. Its stdout mentions a
# VM-local ZIP. Validate every such reference against that same verified
# artifact's reader interval. The ZIP itself must never appear.
probe=re.compile(rb'GPU-RUN004-CHUWI-([0-9]{8}-[0-9]{6})')
for p,b in files.items():
    assert not p.lower().endswith(('.zip','.img','.bin','.elf','.o','.so','.key')),p
    found=probe.findall(b)
    if not found:
        continue
    assert re.fullmatch(r'evidence/[RN]4-R[0-9]+-[0-9]+/guest.log',p) and len(found)==1,p
    ts=files[p.removesuffix('guest.log')+'timeline.tsv'].decode()
    stage=dict(x.split('\t',1) for x in ts.splitlines())
    stamp=datetime.strptime(found[0].decode(),'%Y%m%d-%H%M%S').strftime('%Y-%m-%dT%H:%M:%SZ')
    assert stage['reader']<=stamp<=stage['reader-ctf'],p
    assert ('Готово. Передайте только GPU-RUN004-CHUWI-'+found[0].decode()+'.zip').encode() in b.splitlines(),p
with zipfile.ZipFile(zname,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    for p,b in sorted(files.items()):
        z.writestr(p,b)
with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(zname) as z:
    assert z.testzip() is None
    assert len(set(z.namelist()))==len(files)==len(z.namelist())
    # Check the entire extracted delivery and each original evidence manifest.
    z.extractall(tmp)
    for r in runs:
        for a in r['artifacts']:
            key=r['stage']+'-'+str(a['id'])
            sp.run(['sha256sum','--strict','-c','SHA256SUMS.txt','--quiet'],cwd=Path(tmp)/'evidence'/key,check=True)
    sp.run(['sha256sum','--strict','-c','SHA256SUMS.txt','--quiet'],cwd=tmp,check=True)
    folder=Path(tmp)
    script=folder.resolve()/'gpu-n150/tools/compare_runs.py'
    ev=folder.resolve()/'evidence'
    tool=folder.resolve()/'gpu-n150/run004'
    py=[sys.executable,'-B']
    sp.run(py+['-m','unittest','-q','test_replay','test_padding','test_version','test_spec_types','test_abi','test_safety','test_summary','test_collector'],cwd=tool,check=True)
    sp.run(['bash','local.sh'],cwd=tool,check=True,stdout=sp.DEVNULL)
    sp.run(py+[tool.parent/'ci/test_ci.py'],cwd=tool,check=True,stdout=sp.DEVNULL)
    report=tool.parent/'evidence/run004'
    def evidence(r):
        a,=[x for x in r['artifacts'] if '-evidence-' in x['name']]
        return ev/(r['stage']+'-'+str(a['id']))
    a0=ev/'A0-R06-17162424737'
    a1=ev/'A1-R02-17171581051'
    assert sp.check_output(py+[tool/'abi.py','baseline',a1])==(report/'baseline.json').read_bytes()
    assert sp.check_output(py+[tool/'drain_model.py'])==(report/'drain-model.log').read_bytes()
    for r in runs:
        d=evidence(r)
        outs=[x for x in r['artifacts'] if '-outputs-' in x['name']]
        if r['conclusion']=='success':
            output,=outs
            inventory=ev/(r['stage']+'-'+str(output['id']))
            modules=json.loads((d/'inspection.json').read_text())
            assert len(modules)==6
            assert set(p.name for p in inventory.glob('*.json'))=={n+'.json' for n in modules}|{'manifest.json'}
            for name,details in modules.items():
                assert json.loads((inventory/(name+'.json')).read_text())==details
        else:
            assert r['stage']=='R4-R01' and not outs
            assert json.loads((d/'status.json').read_text())['execution']=='FAIL'
    for r in index['runs']:
        if r['conclusion']!='success':
            continue
        d=evidence(r)
        if r['stage'].startswith('R4'):
            vm=d
            args=[a0]
        else:
            n4=d
            args=[]
        b=sp.check_output(py+[tool/'verify_run.py',d,r['sha'],*args])
        assert b==(report/(r['stage']+'.json')).read_bytes()
    assert sp.check_output(py+[script,a1,n4])==(report/'compare-A1-N4.json').read_bytes()
    assert sp.check_output(py+[tool/'spec_types.py',vm,n4])==(report/'spec-types.json').read_bytes()
    assert sp.check_output(py+[tool/'release_delta.py',vm,a1,n4])==(report/'release-delta.json').read_bytes()
    assert vm==evidence(last)
    for src,dst in [('padded-unix.json','padded-unix.json'),('version-proof.json','version-proof.json'),
                    ('drain.log','R4-R03-drain.log')]:
        assert (vm/src).read_bytes()==(report/dst).read_bytes()
    # This is consistency of the public record only. Private replay stays separate.
    owner=json.loads((report/'owner-summary.json').read_text())
    assert owner['runtime']=='TARGET RUNTIME ABI UNVERIFIED' and owner['installation']=='NOT APPROVED'
    assert owner['VM']['run']==str(last['id']) and owner['VM']['unix_ctf_reference_matches'] is True
    assert owner['VM']['version_probe']==dict(matches_control=False,matches_original=False,matches_target=True)
    print('Offline validation OK. All artifact checksums OK')
    for p in paths:
        assert (Path(tmp)/p).read_bytes()==git('show','FETCH_HEAD:'+p)
print('Git matches',len(paths),'pages',len(md),'ZIP files',len(files),'bytes',os.stat(zname).st_size,'SHA256',sha(Path(zname).read_bytes()))
print('HEAD',rev,'code',source,'build',last['sha'])
