"""Offline qualification in a clean extraction. No checkout or connection required."""
import shutil,csv,json,os,re,sys,subprocess as sp,tempfile
from pathlib import Path
import git12 as g
from actions12 import validate as validate_actions
from git12 import read,require,sha
import verify_delivery as old
HERE=Path(__file__).resolve().parent
GPU=HERE.parent
ROOT=GPU.parent
REC=GPU/'evidence/run012'
SRC=ROOT/'evidence'
PRIOR=GPU/'run011'


def run(*items):
    env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
    p=sp.run([sys.executable,'-B',*items],env=env,cwd=ROOT,stdout=sp.PIPE,stderr=sp.STDOUT)
    if p.returncode:
        print(p.stdout.decode(errors='replace'),flush=True)
        raise ValueError('failed '+str(items))
    return p.stdout


def suites():
    tests=run(GPU/'run010/regression10.py')
    require(tests.rstrip().endswith(b'previous 242 new 57 skipped 0'),'previous 299')
    def passed(log):
        return sorted(re.findall(rb'^test_.*[.][.][.] ok$',log,re.M))
    for folder,label,n in [(PRIOR,'previous75.log',75),(HERE,'new.log',NEW)]:
        result=run('-m','unittest','discover','-v','-s',folder)
        require(len(passed(result))==n and passed(result)==passed((SRC/label).read_bytes())
            and re.search(rb'Ran '+str(n).encode()+rb' tests in [^\n]*\n\nOK\s*$',result),'suite '+label)
    run(PRIOR/'tl_checks.py',ROOT,'--expect-fixed')
    print('Previous 299 + 75 = 374, additional regressions',NEW,'no skips. TL003/004 controls OK',flush=True)


def checks(tl,prior):
    test=tl/'checks/tl_005_006.py'
    require(sha(test)==sha(HERE/test.name),'original TL script')
    require(run(test,prior,'--baseline')==(REC/'tl-before.json').read_bytes()==
            (tl/'proof/tl_baseline.json').read_bytes(),'accepted failures')
    require(run(test,ROOT)==(REC/'tl-after.json').read_bytes(),'103 scenarios')
    print('TL005/006 baseline 18 + 17 deviations, corrected 103/103',flush=True)
    for name in ('profiles','chuwi','evidence'):
        # Provide only previously delivered inputs to the independent record reader.
        for f in (ROOT/name).iterdir():
            if f.is_file() and (name=='profiles' or f.name.startswith(('R11-P11-','R11-N02-'))):
                dest=prior/name/f.name
                dest.parent.mkdir(exist_ok=True)
                shutil.copyfile(f,dest)
    require(run(tl/'checks/records11.py',prior)==(tl/'proof/records11.json').read_bytes(),'records11')
    print('N02 reference 312 files, 26 amd64 ELF, P11 baseline verified',flush=True)
    def rows(path):
        with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))
    a=rows(tl/'03-CHECKS-RU.csv')
    b=rows(GPU/'docs/RUN012-CHECKS.csv')
    require([r[:2] for r in a]==[r[:2] for r in b] and len(b)==22 and
        all(len(r)==8 and r[4:7]==['NOT TESTED']*3 for r in b[1:]),'hardware matrix')


def native(tmp,manifest):
    import desktop12,probe12
    stages=manifest['actions']
    validate_actions(stages)
    for r in stages:
        stage=r['stage']
        v=probe12.validate if stage.startswith('R12-K') else desktop12.validate
        req=old.job(SRC,r,tmp/stage,v)
        require(req['scope']=='INVENTORY','wrong scope')
    history=read(ROOT/'history/RUN011-manifest.json')['actions']
    for r in history:
        if r['stage'] in ('R11-P02','R11-P11','R11-N02','R11-P04','R11-P05','R11-P06','R11-P07'):
            old.job(SRC,r,tmp/r['stage'])
    for row in read(ROOT/'history/RUN010-used.json'):
        stage=row['stage']
        for a in row['artifacts']:
            dest=tmp/stage/('evidence' if '-evidence-' in a['name'] else 'outputs')
            p=SRC/(stage+'-'+str(a['id'])+'.zip')
            require(p.stat().st_size==a['size_in_bytes'] and
                old.extract(p,dest,a['digest'][7:])==a['n'],'retained '+stage)
        require(read(tmp/stage/'evidence/manifest.json')['SHA']==row['sha'],'history '+stage)
    require(json.loads(run(HERE/'consumer12.py',tmp/'R10-K02/evidence'))==
            read(REC/'consumer-before.json'),'K02 imports')
    def ev(name):return tmp/name/'evidence'
    import gate12,jointgate12,ast
    k01=ev('R12-K01')
    require(gate12.source_only(k01) and (k01/'proto.sha256').stat().st_size==83
            and not (k01/'inspected12.json').exists()
            and probe12.validate(k01)==ast.literal_eval((k01/'inspection.log').read_text().strip()),
            'original K01 rejection')
    k=ev('R12-K02')
    require(read(k/'gate12.json')==dict(sha256=sha(k/'inspected12.json'),equal=True,
        source_only=True,functional=True) and gate12.source_only(k) and
        sha(k/'inspected12.json')==sha(k.parent/'outputs/inventory.json') and
        read(k/'host-c12.json')==read(k/'portable12.json'),'sealed K02')
    table=tmp/'declarations.json'
    require(json.loads(run(HERE/'compare12.py',ev('R11-P02'),ev('R10-K02'),k,table))==
            read(REC/'abi12.json') and sha(table)==sha(SRC/'abi-219.json'),'ABI table')
    print('K01 historical failure, K02 101 units, 219 declarations, 203 matches',flush=True)
    for r in stages:
        stage=r['stage']
        if not stage.startswith('R12-J'):continue
        path=ev(stage)
        result=desktop12.validate(path)
        v=jointgate12.verdict(result)
        if stage=='R12-J01':
            require(v==dict(mate=True,glx=False,xi2=False) and
                    all('BadShmSeg' in (path/f'desk-{i}-candidate.log').read_text()
                        for i in [1,2]) and 'events id=9 raw=0 core=0 wanted=1' in
                        (path/'xi12.log').read_text(),'J01 negative controls')
        else:
            report=read(path/'gate12.json')
            require(report==dict(sha256=sha(path/'inspected12.json'),equal=True,
                    no_collection=True,**v) and result==read(path/'inspected12.json')
                    and all(v.values())==(r['run'][3]=='success'),'functional gates '+stage)
        require(json.loads(run(HERE/'link12.py',k,path))==read(REC/('link-'+stage[4:]+'.json')),
                'ELF and dependency review '+stage)
        print(stage,v,flush=True)
    print('Actions identity, execution status and internal inventories verified',flush=True)


def local():
    action_tests=run(GPU/'ci/test_actions12.py')
    require(re.search(rb'Ran 10 tests in [^\n]*\n\nOK\s*    require(run(HERE/'front12.py',SRC/'readonly')==(REC/'front12.log').read_bytes(),'nested')
    require(json.loads(run(HERE/'portable12.py'))==read(REC/'portable12.json'),'C probes')
    require(run(HERE/'param12.py')==(REC/'param12.log').read_bytes(),'GETPARAM and PAT')
    require(run(HERE/'scanout12.py')==(REC/'scanout12.log').read_bytes(),'GEM scanout')
    require(json.loads(run(HERE/'tray12.py',SRC/'readonly',SRC/'tray19'))==read(REC/'tray.json'),'Tray')
    require(json.loads(run(HERE/'media12.py',ROOT))==read(REC/'media.json'),'N02 VA')
    require(json.loads(run(HERE/'recovery12.py'))['plan_errors']==[],'BE')
    print('ASan/UBSan C, VA symbols, Tray callbacks and storage, BE plan verified',flush=True)


NEW=26
if __name__=='__main__':
    require(__debug__ and sys.version_info>=(3,11),'Python 3.11+ without -O')
    print('SHA256SUMS',old.inventory(ROOT),flush=True)
    with tempfile.TemporaryDirectory(dir=os.getenv('OI_VERIFY_TMP')) as work:
        tmp=Path(work)
        prior=tmp/'baseline'
        tl=tmp/'review'
        require(old.extract(ROOT/g.TL,tl,g.ASSIGNMENT)==15,'assignment')
        data=g.replay(ROOT,prior)
        checks(tl,prior)
        suites()
        native(tmp,data)
        local()
    print('RUN012 offline evidence verified. Published HOLD. Chuwi NOT TESTED.')
,action_tests),'Actions evidence contract')
    require(run(HERE/'front12.py',SRC/'readonly')==(REC/'front12.log').read_bytes(),'nested')
    require(json.loads(run(HERE/'portable12.py'))==read(REC/'portable12.json'),'C probes')
    require(run(HERE/'param12.py')==(REC/'param12.log').read_bytes(),'GETPARAM and PAT')
    require(run(HERE/'scanout12.py')==(REC/'scanout12.log').read_bytes(),'GEM scanout')
    require(json.loads(run(HERE/'tray12.py',SRC/'readonly',SRC/'tray19'))==read(REC/'tray.json'),'Tray')
    require(json.loads(run(HERE/'media12.py',ROOT))==read(REC/'media.json'),'N02 VA')
    require(json.loads(run(HERE/'recovery12.py'))['plan_errors']==[],'BE')
    print('ASan/UBSan C, VA symbols, Tray callbacks and storage, BE plan verified',flush=True)


NEW=26
if __name__=='__main__':
    require(__debug__ and sys.version_info>=(3,11),'Python 3.11+ without -O')
    print('SHA256SUMS',old.inventory(ROOT),flush=True)
    with tempfile.TemporaryDirectory(dir=os.getenv('OI_VERIFY_TMP')) as work:
        tmp=Path(work)
        prior=tmp/'baseline'
        tl=tmp/'review'
        require(old.extract(ROOT/g.TL,tl,g.ASSIGNMENT)==15,'assignment')
        data=g.replay(ROOT,prior)
        checks(tl,prior)
        suites()
        native(tmp,data)
        local()
    print('RUN012 offline evidence verified. Published HOLD. Chuwi NOT TESTED.')
