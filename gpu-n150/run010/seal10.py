"""Re-run the release gate on disposable copies of original K02 evidence."""
import json,os,shutil,subprocess as sp,sys,tempfile
from pathlib import Path
from tables10 import check
GPU=Path(__file__).resolve().parents[1]
CASES=('original','no-request','wrong-scope','missing-both','drift','wrong-host','private',
       'cmd','handler','flags','section','bytes','slot','dispatch','output','duplicate',
       'renamed','rc','packages','missing-profile','wrong-elf','relocation')


def mutate(ev,out,case):
    def edit(path,fn):
        row=json.loads(path.read_bytes())
        fn(row)
        path.write_text(json.dumps(row))
    if case=='original':return
    if case=='no-request':(ev/'request.json').unlink()
    elif case=='wrong-scope':edit(ev/'request.json',lambda d:d.update(scope='SESSION'))
    elif case in ('missing-both','wrong-host','private','drift'):
        for name in ('uapi-prepare.json','uapi-inspect.json'):
            f=ev/name
            if case=='missing-both':edit(f,lambda d:d.pop('asm/ioctl.h'))
            if case=='private':edit(f,lambda d:d['linux/bits.h'].update(source='host'))
            if case=='wrong-host':edit(f,lambda d:d['linux/types.h'].update(sha256='?'))
            if case=='drift':f.write_bytes(f.read_bytes()+b' ');break
    elif case=='dispatch':(ev/'dispatch10.log').write_bytes(b'')
    elif case=='output':edit(out/'headless.json',lambda d:d.update(result='FAIL'))
    elif case=='packages':(ev/'packages-after.txt').write_bytes(b'changed\n')
    elif case=='relocation':
        f=ev/'isolated/display/elfdump-r.txt'
        before=f.read_bytes()
        after=before.replace(b'i915_gem_create_ioctl',b'wrong_handler')
        check(after!=before,'relocation fixture')
        f.write_bytes(after)
    elif case in ('duplicate','renamed','rc'):
        f=ev/'steps.tsv'
        ledger=f.read_text()
        f.write_text(ledger.replace('uapi-c\t0',dict(duplicate='uapi-c\t1\nuapi-c\t0',
                     renamed='unknown\t0',rc='uapi-c\t1')[case]))
    else:
        def change(d):
            a=d['display']
            if case=='cmd':a['rows'][6]['cmd']='80106446'
            elif case=='handler':d['headless']['rows'][7]['handler']='foreign'
            elif case=='flags':a['rows'][58]['flags']^=32
            elif case=='section':a['section_sha256']='0'*64
            elif case=='bytes':a['bytes']-=1
            elif case=='slot':a['start']+=24
            elif case=='wrong-elf':a['sha256']='0'*64
            elif case=='missing-profile':d.pop('display')
            else:raise ValueError(case)
        edit(ev/'tables10.json',change)


def controls(source,outputs):
    return exercise(source,outputs,'R10-K02',CASES,mutate,('ci','run010','evidence/run010'))


def exercise(source,outputs,stage,cases,change,parts):
    expected=json.loads((source/'status.json').read_bytes())
    check(expected['execution']=='PASS' and expected['stage']==stage,'baseline')
    env=dict(os.environ,**{k+'_OUTCOME':'success' for k in ('PREPARE','HOSTED','VM','INSPECT')})
    results={}
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)/'gpu-n150'
        for part in parts:shutil.copytree(GPU/part,root/part)
        shutil.copyfile(source/'request.json',root/'ci/request.json')
        for case in cases:
            with tempfile.TemporaryDirectory(dir=d) as work:
                ev=Path(work)/'evidence'
                out=Path(work)/'outputs'
                for src,dst in ((source,ev),(outputs,out)):
                    shutil.copytree(src,dst)
                    for name in ('manifest.json','SHA256SUMS.txt'):(dst/name).unlink()
                for name in ('status.json','STATUS.txt'):(ev/name).unlink()
                change(ev,out,case)
                p=sp.run([sys.executable,'-B',root/'ci/seal.py'],env=env,cwd=work,
                         text=True,capture_output=True,timeout=60)
                good=case=='original'
                check(p.returncode==(0 if good else 1) and 'Traceback' not in p.stderr+p.stdout,
                      case+' exit '+p.stderr[-200:])
                status=json.loads((ev/'status.json').read_bytes())
                check(status==expected if good else status['execution']=='FAIL',case+' verdict')
                check((out/'manifest.json').exists()==(out/'SHA256SUMS.txt').exists()==good,case+' output')
                for target in ([ev,out] if good else [ev]):
                    sp.run(['sha256sum','-c','--strict','--quiet','SHA256SUMS.txt'],cwd=target,check=True)
                results[case]=[p.returncode,status['execution'],status.get('error')]
    return results


if __name__=='__main__':
    print(json.dumps(controls(*map(Path,sys.argv[1:])),indent=2))
