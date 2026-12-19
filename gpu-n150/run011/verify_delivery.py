"""Offline verifier. Run with Python 3.11+ from a new extraction. No VM or GPU needed."""
import csv,gzip,json,os,re,subprocess as sp,sys,tempfile
from pathlib import Path
from zipfile import ZipFile
from git11 import sha,read,require,replay,PRIOR,HISTORY,ASSIGNMENT,TL,REPO,BRANCH,REQ
import sources11,ips11,handoff11

HERE=Path(__file__).resolve().parent
GPU=HERE.parent
ROOT=GPU.parent
REC=GPU/'evidence/run011'
PY=[sys.executable,'-B']


def inventory(d):
    lines=(d/'SHA256SUMS.txt').read_text().splitlines()
    table={n:h for h,n in (s.split('  ',1) for s in lines)}
    names=set()
    for f in d.rglob('*'):
        require(not f.is_symlink(),'symlink '+str(f))
        if f.is_file():names.add(str(f.relative_to(d)))
    require(len(lines)==len(table) and names==set(table)|{'SHA256SUMS.txt'},'inventory '+str(d))
    for k,v in table.items():require(sha(d/k)==v,k)
    return len(table)


def extract(path,dest,digest):
    require(sha(path)==digest,'ZIP digest '+path.name)
    with ZipFile(path) as a:
        names=a.namelist()
        require(len(names)==len(set(names)) and all(not n.startswith('/') and '\\' not in n and
                '..' not in Path(n).parts and str(Path(n))==n.rstrip('/') for n in names),'archive names')
        require(a.testzip() is None,'ZIP CRC '+path.name)
        a.extractall(dest)
    return inventory(dest)


def job(src,r,tmp,validator=None):
    stage=r['stage']
    jt=r['jobInfo']
    require(r==read(src/'jobs'/(stage+'.json')) and jt['id']==r['job'] and jt['run_id']==r['id'] and
            r['attempt']==1 and r['run'][1:]==[r['id'],'completed',jt['conclusion']] and
            jt['status']=='completed' and jt['conclusion'] in ('success','failure'),'job identity')
    log=(src/'jobs'/(stage+'.log')).read_text(errors='replace')
    steps=jt['steps']
    ok=jt['conclusion']=='success'
    require(r['sha'] in log and len(steps)==12 and all(s['status']=='completed' for s in steps)
            and any(s['conclusion']=='failure' for s in steps)!=ok and
            (not ok or all(s['conclusion']=='success' for s in steps)),'job steps')
    ev=tmp/'evidence'
    out=tmp/'outputs'
    require(len(r['artifacts'])==1+ok,'artifact count')
    total=0
    for a in r['artifacts']:
        label='evidence' if '-evidence-' in a['name'] else 'outputs'
        location=src.parent/'chuwi' if stage.startswith('R11-N') and label=='outputs' else src
        path=location/(stage+'-'+str(a['id'])+'.zip')
        require(path.stat().st_size==a['size_in_bytes'] and str(a['id']) in log and
                a['name']==f"gpu-{stage}-{label}-{r['sha']}-{r['id']}-1" and
                a['workflow_run']['id']==r['id'] and a['workflow_run']['head_branch']==BRANCH,'artifact')
        n=extract(path,tmp/label,a['digest'].removeprefix('sha256:'))
        require(a['internal']==n,'internal checks')
        total+=n
    m=read(ev/'manifest.json')
    req=read(ev/'request.json')
    status=read(ev/'status.json')
    require(m['SHA']==r['sha'] and m['RUN_ID']==str(r['id']) and m['RUN_ATTEMPT']=='1' and
            m['REPOSITORY']==REPO and m['REF']=='refs/heads/'+BRANCH and
            m['request']==req and req['stage']==stage and m['pins']==read(GPU/'ci/pins.json'),'manifest')
    require(m['files']=={str(f.relative_to(ev)):f.stat().st_size for f in ev.rglob('*')
            if f.is_file() and f not in (ev/'SHA256SUMS.txt',ev/'manifest.json')},'evidence list')
    require(status['stage']==stage and status['execution']==('PASS' if ok else 'FAIL') and
            status['hardware']==status['driver_load']=='NOT TESTED' and
            status['runtime_abi']=='UNVERIFIED','status')
    if ok:
        output=read(out/'manifest.json')
        require(output['sha']==r['sha'] and output['run']==str(r['id']) and output['stage']==stage and
                output['attempt']=='1' and all(s=='success' for s in status['outcome'].values()) and
                (ev/'packages-before.txt').read_bytes()==(ev/'packages-after.txt').read_bytes()!=b'','outputs')
        if validator is not None:
            require(validator(ev)==read(out/'inventory.json'),'current qualification')
        elif stage in ('R11-P01','R11-P02','R11-P03','R11-P04','R11-P05','R11-P06','R11-P07','R11-P08','R11-P09','R11-P10','R11-P11'):
            import witness11,desk_trial11
            inventory_fn={'R11-P01':sources11.validate,'R11-P02':ips11.validate,'R11-P03':witness11.validate,
                          'R11-P04':desk_trial11.validate,'R11-P05':desk_trial11.validate,'R11-P06':desk_trial11.validate,'R11-P07':desk_trial11.validate,'R11-P08':desk_trial11.validate,'R11-P09':desk_trial11.validate,'R11-P10':desk_trial11.validate,'R11-P11':desk_trial11.validate}[stage]
            require(inventory_fn(ev)==read(out/'inventory.json'),'inventory replay')
            if stage.startswith('R11-P') and (ev/'desktop11.json').exists():
                handoff11.sessions(ev,read(out/'inventory.json'))
            if stage=='R11-P08':
                require(read(out/'inventory.json')==read(REC/'P08-review.json') and all(
                    sha(ev/('desk-%d.log'%i))==sha(REC/('P08-%d.log'%i)) for i in [1,2]),'preserve P08')
        elif stage.startswith('R11-N'):
            import inspect11
            require(inspect11.validated(ev,out),'native qualification')
            if stage=='R11-N02':
                require(read(ev/inspect11.FILE)==read(REC/'N02-review.json'),'review')
                for i in [1,2]:
                    for stem,original in [('client',f'r10-{i}-client'),('mate',f'mate11-{i}'),
                                          ('tray',f'mate11-{i}-tray')]:
                        require(sha(ev/(original+'.log'))==sha(REC/f'N02-{i}-{stem}.log'),'retained log')
                require(json.loads(run([HERE/'controls11.py',ev,out]))==read(REC/'N02-controls.json'),
                        'negative controls')
        else:raise ValueError('unrecognized stage '+stage)
    else:
        if stage=='R11-P04':
            import xinputs11
            rows=read(ev/'r8-downloads.json')
            url=xinputs11.pins()[xinputs11.SERVER][0]
            require(rows==read(REC/'P04-downloads.json') and
                    rows[-2:]==[dict(url=k,error=v) for k,v in zip(xinputs11.locations(url),[28,22])]
                    and status['outcome']==dict(PREPARE='failure',HOSTED='skipped',VM='skipped',INSPECT='skipped')
                    and "no verified source" in (ev/'prepare.log').read_text(),'P04 stage of failure')
        if stage=='R11-P05':
            trace=(ev/'prepare.log').read_text()
            require('FileNotFoundError' in trace and 'inputs/components' in trace and
                    'directory.mkdir()' in trace and status['outcome']['VM']=='skipped','P05 clean input')
        if stage=='R11-P06':
            import xinputs11
            xinputs11.verify(ev)
            ledger=read(ev/'ips-transfer.json')
            require(len(ledger['files'])==155 and not ledger['errors'] and
                    "has no attribute 'file_digest'" in (ev/'guest.log').read_text() and
                    status['outcome']['VM']=='failure','P06 Python')
        if stage=='R11-P07':
            import xinputs11 as src
            rows=read(ev/'x11-downloads.json')
            require(rows==read(REC/'P07-downloads.json') and rows.keys()==src.pins().keys()
                    and status['outcome']==dict(PREPARE='failure',HOSTED='skipped',VM='skipped',INSPECT='skipped')
                    and 'no source '+src.pins()[src.x.XKB][0] in (ev/'prepare.log').read_text(),'P07 prepare')
            for k,(url,pin) in src.pins().items():
                if k in (src.x.XKB,src.SERVER):
                    codes=[28,22,35,22,28] if k==src.x.XKB else [28,22,28,22,28,22,22,22]
                    require([r.get('error') for r in rows[k]]==codes and
                            all('sha256' not in r for r in rows[k]),'P07 missing '+k)
                else:
                    require(rows[k]==[dict(url=url,error=28),dict(url=src.locations(url)[1],sha256=pin)],
                            'P07 verified '+k)
        if stage=='R11-N01':
            import failed11
            require(failed11.n01(ev)==read(REC/'N01-replay.json'),'N01 evidence')
        require('failure' in status['outcome'].values() or any(
                s['conclusion']=='failure' and 'Seal' in s['name'] for s in steps),'failure not recorded')
    print(stage,r['id'],jt['conclusion'],'steps',len(steps),'sums',total,flush=True)
    return req


def retained(tmp,actions):
    handoff11.desktop_pair(tmp)
    for row in actions:
        stage=row['stage']
        ev=tmp/stage/'evidence'
        if not (ev/'desktop11.json').exists():continue
        name=stage.removeprefix('R11-')
        inv=tmp/stage/'outputs/inventory.json'
        if row['run'][3]=='success':
            require(sha(inv)==sha(REC/(name+'-review.json')),'retained inventory '+name)
        for i in [1,2]:
            source=ev/('desk-%d.log'%i)
            require(sha(source)==sha(REC/(name+'-%d.log'%i)),'retained desktop '+name)
            if inv.is_file():
                verdict=read(inv)['desktop'][i-1]
                if 'private_gi' in verdict:
                    handoff11.bindings(source.read_text(errors='replace'),verdict)
            if name=='P09':
                text=source.read_text(errors='replace')
                require("signal 'middle_click' is invalid" in text and 'CAJA quit=0 exited=0 removed=True'
                        in text and 'Failed to unregister client' not in text,'P09 packaged Caja')
        if name=='P09':
            repair=read(ev/'repair11.json')
            require('ld: fatal: library -lnotify: not found' in (ev/'repair11.log').read_text(errors='replace')
                    and 'caja_error' in repair and 'caja_binary' not in repair and 'marco_binary' in repair
                    and all(v['result']=='BLOCKED' for v in read(inv)['desktop']),'P09 linker control')


def run(cmd,cwd=ROOT,expected=0,**kw):
    p=sp.run(PY+cmd,cwd=cwd,stdout=sp.PIPE,stderr=sp.STDOUT,**kw)
    if p.returncode!=expected:
        print(p.stdout.decode(errors='replace')[-3500:])
        raise ValueError('unexpected return '+str(cmd))
    return p.stdout


def past(tl,prior):
    require((tl/'proof/tl_checks.py').read_bytes()==(HERE/'tl_checks.py').read_bytes(),'TL script')
    require((tl/'02-IDENTITY9.json').read_bytes()==(REC/'owner.json').read_bytes()==
            run([prior/'gpu-n150/run009/identity9.py','answer'],input=(tl/'proof/ips-example.txt').read_bytes()),
            'owner answer')
    print(run([tl/'proof/verify_tl.py',prior]).decode().strip(),flush=True)
    for tree,extra,rc,log in [(prior,[],0,'before.log'),(prior,['--expect-fixed'],1,'before-fixed.log'),
                              (ROOT,['--expect-fixed'],0,'after.log')]:
        require(run([tl/'proof/tl_checks.py',tree,*extra],expected=rc)==(REC/log).read_bytes(),log)
    print('TL: defects reproduced, strict rejection on base, both fixed controls OK',flush=True)
    def table(p):
        with p.open(encoding='utf-8-sig') as f:return list(csv.reader(f))
    handoff11.preservation(table(GPU/'docs/RUN011-CHECKS.csv'),table(tl/'03-CHECKS-RU.csv'))
    sp.run(PY+[prior/'gpu-n150/run010/verify_delivery.py'],cwd=prior,check=True)


def local():
    import tray_contract11 as ui
    require(ui.exercise(ROOT/'evidence/readonly')==read(REC/'tray-contract.json'),'tray interface')
    print('Tray UI: pinned autostart, activation, popup, diagnostic actions, exit, tooltip, position OK',flush=True)
    raw=run([GPU/'run010/regression10.py'])
    require(raw.rstrip().endswith(b'previous 242 new 57 skipped 0'),'baseline count')
    print('Current tree, 299 original checks, 0 skipped',flush=True)
    suite=run(['-m','unittest','discover','-v','-s',HERE])
    print(suite.decode(),flush=True)
    found=re.search(rb'Ran ([1-9][0-9]+) tests in .*\n\nOK\s*$',suite)
    require(found and int(found[1])>=75,'new suite or skips')
    def passed(log):
        return sorted(re.findall(rb'^test_.*[.][.][.] ok$',log,re.M))
    require(len(passed(suite))==int(found[1]) and
            passed(suite)==passed((ROOT/'evidence/run011.log').read_bytes()),'test log mismatch')
    require((ROOT/'evidence/current299.log').read_bytes().rstrip().endswith(b'previous 242 new 57 skipped 0')
            and b'RUN010 offline evidence verified' in (ROOT/'evidence/prior.log').read_bytes(),
            'historical test logs')
    env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
    for path,log in ((GPU/'run009/lfp_checks.py','lfp-local.log'),(HERE/'gem11.py','gem11.log'),
                     (HERE/'input11.py','input11.log'),(HERE/'front11.py','front11.log'),(HERE/'edges11.py','edges11.log')):
        require(run([path],env=env)==(REC/log).read_bytes(),log)
    require(run([HERE/'nested11.py',ROOT/'evidence/readonly'],env=env)==(REC/'nested11.log').read_bytes(),
            'softpipe nested transfers')
    for name,file in [('recovery11','recovery'),('integration11','integration'),('test_stream','stream')]:
        require(json.loads(run([HERE/(name+'.py')]))==read(REC/(file+'.json')),name)
    require(run([HERE/'test_clock.py'])==gzip.decompress((ROOT/'evidence/timing.json.gz').read_bytes()),
            'raw timing')
    print('ASan/UBSan C probes, model reports and raw time series OK. Local LSan excluded.',flush=True)


def main():
    require(__debug__ and sys.version_info>=(3,11),'Python 3.11+ without -O')
    os.environ['PYTHONDONTWRITEBYTECODE']='1'
    print('RUN011 outer SHA-256',inventory(ROOT),flush=True)
    with tempfile.TemporaryDirectory() as w:
        tmp=Path(w)
        prior=tmp/'prior'
        tl=tmp/'tl'
        require(extract(ROOT/HISTORY,prior,PRIOR)==698 and extract(ROOT/TL,tl,ASSIGNMENT)==19,'baseline')
        m=replay(ROOT,prior)
        require(extract(ROOT/handoff11.RESUME,tmp/'resume',handoff11.DIGEST)==7,'recovery')
        handoff11.recovery(ROOT,tmp/'resume',m)
        actions=m['actions']
        require([r['stage'] for r in actions[:2]]==['R11-P01','R11-P02'] and
                len(actions)>=3,'job history')
        for r in actions:
            req=job(ROOT/'evidence',r,tmp/r['stage'])
        retained(tmp,actions)
        require(req==read(ROOT/REQ),'current request')
        k02=tmp/'k02'
        ref=next(x for x in read(prior/'GIT-MANIFEST.json')['actions'] if x['stage']=='R10-K02')
        art=next(a for a in ref['artifacts'] if a['id']==17305922164)
        extract(prior/'evidence/R10-K02-17305922164.zip',k02,art['digest'].removeprefix('sha256:'))
        require(json.loads(run([HERE/'abi11.py',tmp/'R11-P02/evidence',k02]))==read(REC/'abi11.json'),'ABI')
        require(json.loads(run([HERE/'sdk11.py',tmp/'R11-P02/evidence',k02]))==read(REC/'sdk.json'),'SDK')
        require(json.loads(run([HERE/'gaps11.py',tmp/'R11-P02/evidence',k02]))==read(REC/'gaps.json'),'missing CTF')
        import package11
        package11.check(ROOT,tmp,actions)
        local()
        past(tl,prior)
    print('RUN011 offline evidence verified. Chuwi NOT TESTED. Published HOLD.')


if __name__=='__main__':main()
