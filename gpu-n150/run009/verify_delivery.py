"""Full, disposable, offline replay. Run at the root of the extracted handoff."""
from pathlib import Path
import hashlib,json,subprocess as sp,sys
import contract as c
from contract import require,GPU
import git9,ledger9,inspect9,readiness9,kernel9,replay9,ips,desktop,mesa9,media_review,objects
from patch_audit import inventory,trace
from inspect_stack import load
sys.path.insert(0,str(GPU/'ci'))
from request_input import read_request
ROOT=GPU.parent
RECORD=GPU/'evidence/run009'
PY=[sys.executable,'-B']
FIELDS={'status','rc','error','log_sha256','iHD','gallium','glx','private_pc','runtime_sha256',
        'pkg','abi','xkm','getparam','capabilities','lfp','private_header','vc1_delta','identity9'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def attempt(run,data,hunks):
    stage=run['stage']
    dirs=[ROOT/'evidence'/(stage+'-'+str(a['id'])) for a in run['artifacts']]
    ev,=[p for p in dirs if 'REF' in load(p/'manifest.json')]
    m=load(ev/'manifest.json')
    req=read_request(ev/'request.json')
    require(m['REF']=='refs/heads/'+data['branch'] and m['request']==req and
            m['pins']==data['pins'] and req['stage']==stage and req['scope']=='UNIFIED','reference')
    success=run['conclusion']=='success'
    status=load(ev/'status.json')
    require(run['status']=='completed' and run['attempt']==1 and run['conclusion'] in ('success','failure')
            and status==run['qualification'] and status['execution']==('PASS' if success else 'FAIL')
            and status['stage']==stage and status['kernel']=='NOT REBUILT' and
            status['hardware']==status['driver_load']=='NOT TESTED','job result')
    require(sum(s['conclusion']=='failure' for s in run['steps'])==0 if success else
            any(s['conclusion']=='failure' for s in run['steps']),'failed step')
    for art in run['artifacts']:
        require(art['name'].endswith(run['sha']+'-'+str(run['id'])+'-1') and
                art['name'].startswith('gpu-'+stage+'-') and not art['expired'] and
                len(bytes.fromhex(art['digest'].removeprefix('sha256:')))==32,'artifact identity')
    if stage=='R9-U02':
        first,=[d for d in (ROOT/'evidence').glob('R9-U01-*') if (d/'status.json').is_file()]
        errors=(RECORD/'R9-U02-errors.log').read_text()
        require(not success and len(dirs)==1 and status['guest']==[''] and
                status['steps']=={'stack-controls':'0'} and status['outcome']==dict(
                  PREPARE='success',HOSTED='success',VM='failure',INSPECT='failure') and
                'timed out after 290 minutes' in errors and 'MISSING_TRIALS' in errors,
                'U02 infrastructure status')
        require(load(ev/'inspection-error.json')==dict(code='MISSING_TRIALS',
                  input='evidence/request.json',result='FAIL') and
                'inspection FAIL MISSING_TRIALS' in (ev/'inspection.log').read_text() and
                all(not (ev/name).exists() for name in ('r8-trials.json','guest.log','guest.exit',
                    'timeline.tsv','packages-before.txt','packages-after.txt','r9-review.json')) and
                all((ev/name).read_bytes()==(first/name).read_bytes()
                    for name in ('launcher.sha256','vm-image.sha256')),'U02 evidence')
        print(stage,'FAIL before guest, MISSING_TRIALS',flush=True)
        return req
    if status['outcome']['PREPARE']=='failure':
        require(not success and status['outcome']['VM']=='skipped' and
                not (ev/'r8-trials.json').exists(),'preparation')
        return req
    rows=load(ev/'r8-trials.json')
    compact={k:{i:v for i,v in row.items() if i in FIELDS} for k,row in rows.items()}
    require(compact==load(RECORD/(stage+'-trials.json')),'guest snapshot')
    require(ledger9.ledger(ev)==load(RECORD/(stage+'-stack.json')),'component ledger')
    vm=ips.compare((ev/'packages-before.txt').read_text())
    require(all(load(RECORD/'kernel.json')['snapshot'][k]==v for k,v in vm.items()),'FMRI')
    result=inspect9.audit(ev)
    require(result==load(ev/inspect9.FILE) and (not result['failed'])==success,'inspection mismatch')
    if rows['server9']['status']==rows['interlock']['status']=='PASS':
        import glx9
        require(glx9.verify(ev)==load(RECORD/(stage+'-glx.json')),'GLX import partition')
    if stage>='R9-U03' and rows['inventory']['status']=='PASS':
        import ips9
        require(ips9.audit(ev,ROOT/'evidence')==load(RECORD/'ips-match.json'),'IPS VM identities')
    if stage=='R9-U04':
        import xkm9,resolve9,fini9,relocate
        require(not success and result['failed']==['relocate'] and
                xkm9.historical(ev)==load(RECORD/'R9-U04-xkm.json'),'U04 original XKM')
        runtime=load(ev/'r9-runtime.json')
        require(set(runtime['files'])==set(c.RUNTIME) and
                len([relocate.elf_record(k,v) for k,v in runtime['files'].items()])==25,
                'U04 relocated files')
        relocate.editor_trace(rows['relocate']['commands'])
        require(all(relocate.library_result(names,runtime['startup'][k])==18
                    for k,names in relocate.ORDERS.items()),'U04 library lookup')
        resolve9.check(runtime)
        fini9.verify(ev,*desktop.read(ev,'mesa'))
        logs=desktop.read(ev,'server9')[1]+desktop.read(ev,'relocate')[1]
        errors=(RECORD/'R9-U04-errors.log').read_text().splitlines()
        require(len(errors)==3 and all(line in logs for line in errors),'U04 raw diagnostics')
    if stage=='R9-U03':
        import partial9
        require(partial9.aborted(ev)==load(RECORD/'R9-U03-partial.json'),'original U03')
    if stage=='R9-U01':
        import partial9
        require(partial9.check(ev)==load(RECORD/'R9-U01-partial.json'),'original U01')
    if all(rows[n]['status']=='PASS' for n in ('mesa','xorg','desktop')):
        desktop.audit(ev)
        desktop.path_audit(ev)
        desktop.joint(ev)
        trace(ev,hunks)
    if rows['gmmlib']['status']=='PASS':
        objects.audit(ev)
    if rows['media']['status']=='PASS':
        media_review.audit(ev)
    if success:
        import closure9
        require(closure9.audit(ev)==load(RECORD/(stage+'-closure.json')),
                'dependency closure across consumers')
        out,=[d for d in dirs if d!=ev]
        require(status['guest'][:2]==['stack-complete','0'] and not (ev/'collect.exit').exists()
              and all(x=='success' for x in status['outcome'].values())
              and status['steps']==dict.fromkeys(('installed-tools','stack-build',
                    'packages-unchanged','stack-controls'),'0') and inspect9.validated(ev,out),'seal')
        if stage == 'R9-U05':
            import seal_controls9
            require(seal_controls9.controls(ev)==load(RECORD/'R9-U05-seal.json'),
                    'U05 post-inspection controls')
            print('U05 original seal accepted and 10 modified results refused', flush=True)
        for change in (None,'missing','tamper'):
            replay9.replay(ev,change)
    else:
        require(status['outcome']['INSPECT']=='failure' and len(dirs)==1 and
                load(ev/'inspection-error.json')['code']=='CHECK_FAILED','failure retention')
    print(stage,status['execution'],len(rows)-len(result['failed']),'/',len(rows),result['failed'],flush=True)
    return req


def main():
    sp.run(PY+[GPU/'run008/verify_delivery.py'],cwd=ROOT,check=True)
    data=load(ROOT/'GIT-MANIFEST.json')
    git9.replay(ROOT)
    old=load(RECORD/'prior-actions.json')
    require(old['head']==data['base'] and old['records']==[
            [r['stage'],r['id'],r['job'],r['conclusion'],*[a['id'] for a in r['artifacts']]]
            for r in data['actions'] if not r['stage'].startswith('R9-')],'previous CI identities')
    replay9.historical(ROOT)
    require(kernel9.summarize(ROOT/'evidence')==load(RECORD/'kernel.json'),'kernel replay')
    require(readiness9.summarize(ROOT/"evidence")==load(RECORD/"definitions.json"),"module definitions")
    mesa=kernel9.source(ROOT/'evidence','R8-S06')
    reference=load(RECORD/'mesa-s06.json')
    actual=mesa9.diagnostics(desktop.read(mesa,'mesa')[1])
    require(actual['total']==221 and all(reference[k]==v for k,v in actual.items()),'warnings')
    runs=load(RECORD/'actions.json')['runs']
    require(runs and runs==[r for r in data['actions'] if r['stage'].startswith('R9-')] and
            len({r['id'] for r in runs})==len(runs),'attempt list')
    hunks=inventory(kernel9.source(ROOT/'evidence','R7-F03'))
    for i,run in enumerate(runs,1):
        require(run['stage']=='R9-U%02d'%i,'stage order')
        last=attempt(run,data,hunks)
    require(read_request(GPU/'ci/request.json')==last,'latest request')
    sp.run(PY+['-m','unittest','discover','-s',GPU/'run009','-v'],cwd=ROOT,check=True)
    print('RUN009 offline evidence verified. Latest native result',runs[-1]['conclusion'])


if __name__=='__main__':
    main()
