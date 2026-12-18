"""Reproduce the handoff, including actual failures. No simulation of native success."""
from pathlib import Path
import subprocess as sp
import sys
import ips
import objects
import media_abi
import getparam_review
import shared_stack
import desktop
import decode
from patch_audit import inventory, trace
from replay_ci import verify
from inspect_stack import load, check, review

HERE=Path(__file__).resolve().parent
GPU=HERE.parent
ROOT=GPU.parent
PY=[sys.executable,'-B']
RECORD=GPU/'evidence/run008'
sys.path.insert(0,str(GPU/'ci'))
from request_input import read_request


def attempts(data):
    runs=load(RECORD/'actions.json')['runs']
    check(runs and runs==[r for r in data['actions'] if r['stage'].startswith('R8-')],'attempts')
    check(len(set(r['id'] for r in runs))==len(runs),'repeated run')
    prior,=[p for p in (ROOT/'evidence').glob('R7-F03-*') if (p/'status.json').is_file()]
    hunks=inventory(prior)
    check(hunks==load(RECORD/'patches.json'),'patch audit')
    previous={}
    for num,run in enumerate(runs,1):
        stage=run['stage']
        check(stage=='R8-S%02d'%num and run['attempt']==1 and run['status']=='completed','order')
        dirs=[ROOT/'evidence'/(stage+'-'+str(a['id'])) for a in run['artifacts']]
        ev,=[p for p in dirs if 'REF' in load(p/'manifest.json')]
        m=load(ev/'manifest.json')
        req=read_request(ev/'request.json')
        check(m['REF']=='refs/heads/'+data['branch'] and m['request']==req and
              req['stage']==stage and m['pins']==data['pins'],'source')
        status=load(ev/'status.json')
        success=run['conclusion']=='success'
        check(run['conclusion'] in ('failure','success') and status==run['qualification']
              and status['kernel']=='NOT REBUILT' and status['driver_load']=='NOT TESTED'
              and status['execution']==('PASS' if success else 'FAIL') and status['stage']==stage,
              'workflow status')
        if status['outcome']['PREPARE']=='failure':
            check(not success and status['outcome']['VM']=='skipped' and
                  not (ev/'r8-trials.json').exists(),'preparation failed')
            errors=(RECORD/(stage+'-errors.log')).read_text().splitlines()
            check(errors and all(s in (ev/'prepare.log').read_text() for s in errors),'prepare log')
            print(stage,'FAIL before VM')
            continue
        previous[stage]=ev
        result=review(ev)
        if stage=='R8-S04':
            check(decode.replay(ev)==load(RECORD/'R8-S04-decode.json'),'decoder sample')
            check(desktop.compare(previous['R8-S03'],ev)==load(RECORD/'R8-S04-xorg.json'),
                  'Xorg standalone')
        if result['scope']=='AB' and not result['failed']:
            check(desktop.path_audit(ev)==load(RECORD/(stage+'-paths.json')),'private prefix')
            check(desktop.joint(ev)==load(RECORD/(stage+'-desktop.json')),'joint link')
        audit=trace(ev,hunks)
        check(audit==load(RECORD/(stage+'-patches.json')),'patch decisions')
        check(result==load(ev/'r8-review.json') and (not result['failed'])==success,'guest review')
        rows=load(ev/'r8-trials.json')
        if rows.get('mesa',{}).get('status')=='PASS':
            check(desktop.audit(ev)==load(RECORD/(stage+'-mesa.json')),'Mesa audit')
        if num>=7 and 'media' in rows and 'focus_targets' in rows['media']:
            import media_review
            check(media_review.audit(ev)==load(RECORD/(stage+'-media.json')),'media evidence')
        if 'media' in rows and rows['media'].get('entries'):
            media_abi.match_headers(ev)
        if rows.get('gmmlib',{}).get('status')=='PASS':
            check(objects.audit(ev)==load(RECORD/(stage+'-objects.json')),'GMM object ledger')
        compact={k:{i:v[i] for i in v if i!='commands'} for k,v in rows.items()}
        check(compact==load(RECORD/(stage+'-trials.json')),stage+' trials')
        pkg=ips.compare((ev/'packages-before.txt').read_text())
        prev=load(RECORD/'ips.json')
        check(all(prev[n]==v for n,v in pkg.items()),'FMRI')
        check(status['steps']==dict.fromkeys(('installed-tools','stack-build',
              'packages-unchanged','stack-controls'),'0') and
              status['guest'][:2]==['stack-complete','0'],'guest ledger')
        if success:
            out,=[p for p in dirs if p!=ev]
            check(result==load(out/'r8-review.json'),'output')
        else:
            check(status['outcome']['INSPECT']=='failure' and len(dirs)==1 and
                  load(ev/'inspection-error.json')['code']=='CHECK_FAILED','retained FAIL')
        print(stage,status['execution'],result,flush=True)
    last=GPU/'ci/request.json'
    if any(r['stage'].startswith('R9-') for r in data['actions']):
        last=GPU/'evidence/run009/R8-S10-request.json'
        check(last.read_bytes()==(previous['R8-S10']/'request.json').read_bytes(),'S10 preserved')
    check(read_request(last)==req,'last request')
    check(shared_stack.compare(prior,previous)==load(RECORD/'shared-libraries.json'),
          'shared dependencies')
    if 'R8-S08' in previous:
        native=ROOT/'evidence/R7-R01-17234776599'
        check(getparam_review.audit(previous['R8-S08'],native)==load(RECORD/'GETPARAM.json'),
              'GETPARAM static comparison')


def main():
    sp.run(PY+[GPU/'run007/verify_delivery.py'],cwd=ROOT,check=True)
    data=load(ROOT/'GIT-MANIFEST.json')
    check(data['branch']=='agent/oi-intel-n150-gpu' and all(
          p.startswith('gpu-n150/') or p=='GPU-STATE.md' for p in data['changes']),'scope')
    verify(ROOT)
    attempts(data)
    sp.run(PY+['-m','unittest','discover','-s',HERE,'-v'],cwd=ROOT,check=True)
    print('RUN008 records verified. Offline replay only. No driver execution.')


if __name__=='__main__':
    main()
