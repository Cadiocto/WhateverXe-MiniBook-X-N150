"""Make a single deterministic handoff from a clean Git branch and original downloads."""
from pathlib import Path
import argparse,os,shutil,subprocess as sp,sys,tempfile
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_STORED
import git11,verify_delivery as verify,package11,handoff11
from git11 import sha,require,read
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]


def add(root,k,f):
    require(f.is_file() and not f.is_symlink() and not (root/k).exists(),k)
    (root/k).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(f,root/k)


def bundle(root,output):
    names=sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file())
    require(not any('__pycache__' in k or k.endswith(('.pyc','.pyo')) for k in names),'cache')
    (root/'SHA256SUMS.txt').write_text(''.join(sha(root/n)+'  '+n+'\n' for n in names))
    with ZipFile(output,'x',allowZip64=True) as z:
        for n in sorted(names+['SHA256SUMS.txt']):
            p=root/n
            info=ZipInfo(n,(2026,12,19,0,0,0))
            info.create_system=3
            info.external_attr=(0o100000|(p.stat().st_mode&0o777))<<16
            method=ZIP_STORED if p.suffix in ('.gz','.xz','.zip') else ZIP_DEFLATED
            z.writestr(info,p.read_bytes(),compress_type=method,compresslevel=6)
    return len(names)


def collect(root,tmp,prior,assignment,inputs,resume):
    accepted=tmp/'baseline'
    require(verify.extract(prior,accepted,git11.PRIOR)==698,'RUN010')
    require(verify.extract(assignment,tmp/'tl',git11.ASSIGNMENT)==19,'TL')
    m=git11.create(PROJECT,accepted,root)
    git11.replay(root,accepted)
    add(root,git11.HISTORY,prior)
    add(root,git11.TL,assignment)
    require(sha(resume)==handoff11.DIGEST,'resume ZIP')
    add(root,handoff11.RESUME,resume)
    for r in m['actions']:
        stage=r['stage']
        for a in r['artifacts']:
            n=stage+'-'+str(a['id'])+'.zip'
            folder='chuwi' if stage.startswith('R11-N') and '-outputs-' in a['name'] else 'evidence'
            add(root,folder+'/'+n,inputs/n)
        for suffix in ('json','log'):
            n='jobs/'+stage+'.'+suffix
            add(root,'evidence/'+n,inputs/n)
        verify.job(root/'evidence',r,tmp/stage)
    verify.retained(tmp,m['actions'])
    package11.write(root,tmp,m['actions'])
    package11.check(root,tmp,m['actions'])
    for k in ('prior.log','run011.log','current299.log','timing.json.gz'):
        add(root,'evidence/'+k,inputs.parent/k)
    import tray_contract11 as ui
    for name in ui.PINS:
        n=name+'.py.txt'
        add(root,'evidence/readonly/'+n,inputs.parent/'readonly'/n)
    require(ui.exercise(root/'evidence/readonly')==read(verify.REC/'tray-contract.json'),'tray interface')
    import nested11
    for name,pin in nested11.PINS.items():
        n=name+'.txt'
        f=inputs.parent/'readonly'/n
        require(git11.oid(f.read_bytes())==pin,'Mesa identity '+name)
        add(root,'evidence/readonly/'+n,f)
    link='https://github.com/'+git11.REPO
    lead=(root/'gpu-n150/docs/GPU-RUN011-REPORT.md').read_text()
    jobs='\n'.join('- ['+r['stage']+']('+r['url']+'/job/'+str(r['job'])+') · '+r['run'][3]+
                   ' · '+r['sha'] for r in m['actions'])
    (root/'00-ОТЧЁТ-RU.md').write_text(
        '# Передача Technical Team Lead · GPU-RUN011\n\n'+package11.HOLD+
        '\n[Проверенная ревизия]('+link+'/commit/'+m['head']+') '+m['head']+
        '. Дерево '+m['tree']+'. Последние изменения исходников '+m['latest_code']+'.\n\n'+
        str(len(m['files']))+' файлов Git, '+str(len(m['history']['checkpoints']))+' коммитов, '+
        str(len(list((root/'changes').rglob('*.patch'))))+' патчей, '+str(len(m['changes']))+
        ' изменённых путей относительно '+git11.BASE+'.\n\n'+jobs+
        '\n\n[Полный отчёт и ссылки на материалы](gpu-n150/docs/GPU-RUN011-REPORT.md)\n\n'+
        'Из нового каталога распаковки в изолированной среде Linux amd64 нужны Python 3.11+, Git, GCC с ASan и UBSan, binutils. Проверка не требует сети, установки, доступа к устройству или запуска ELF для OpenIndiana.\n\n'+
        '    sha256sum --check SHA256SUMS.txt\n    python3 -B gpu-n150/run011/verify_delivery.py\n\n'+
        'В chuwi лежит оригинальный архив Outputs с деревом chuwi11.tar.xz. Инструкция и ограничения в [chuwi/README-RU.md](chuwi/README-RU.md). Профили и матрица файлов в profiles.\n\n'+
        'Исходный архив RUN010, поручение и комплект восстановления находятся в history. Не распаковывайте их в корень этого комплекта. Остальные оригиналы Actions и журналы в evidence, контрольные суммы и фиксации в GIT-MANIFEST.json. Расхождение с SHA-256 внешнего ZIP из сопроводительного сообщения останавливает проверку.\n')
    require('OFFLINE ONLY' in lead and 'NOT TESTED' in lead,'missing report limits')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('prior','assignment','inputs','resume','output'):parser.add_argument(n,type=Path)
    args=parser.parse_args()
    require(not args.output.exists() and args.output.suffix=='.zip','new ZIP name required')
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        root=tmp/'package'
        root.mkdir()
        collect(root,tmp,args.prior,args.assignment,args.inputs,args.resume)
        count=bundle(root,args.output)
        print('ZIP',args.output.stat().st_size,sha(args.output),'entries',count+1,flush=True)
        # Bound peak scratch usage. The replay starts solely from the ZIP.
        for child in list(tmp.iterdir()):
            if child.is_dir():shutil.rmtree(child)
        require(verify.extract(args.output,tmp/'fresh',sha(args.output))==count,'clean extraction')
        sp.run([sys.executable,'-B',tmp/'fresh/gpu-n150/run011/verify_delivery.py'],
               cwd=tmp/'fresh',check=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
        require(verify.inventory(tmp/'fresh')==count,'post-verification drift')


if __name__=='__main__':main()
