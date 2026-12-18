"""Offline R7 review. Retain all previous integrity and replay gates."""
from pathlib import Path
import sys
import subprocess as sp
from dsi_sources import symbols
from review_components import trials, load, check, gmm

HERE = Path(__file__).resolve().parent
GPU = HERE.parent
ROOT = GPU.parent
PY = [sys.executable,'-B']
sys.path.insert(0,str(GPU/'run006'))
from review import analyze


def replay():
    sp.run(PY+[GPU/'run006/verify_delivery.py'],cwd=ROOT,check=True)
    data = load(ROOT/'GIT-MANIFEST.json')
    if any(r['stage'].startswith('R9-') for r in data['actions']):
        check(data['base']=='cb5a86a83c6feb8666a590aacd9c8377bd9d3fa3','R8 base')
        check(data['prior_zip_sha256']=='facd0d74df158f1699c1191b1a8223d4d8af49688f58117d5709dc057378dd58','R8 archive')
    elif any(r['stage'].startswith('R8-') for r in data['actions']):
        check(data['base']=='8208f5ae6d32880d62621fdd1ae0338934e6c03c','R7 base')
        check(data['prior_zip_sha256']=='072836197e2429dafee7ca0cd770a567f74c2fb05b4446aa457ca0e255794c06','R7 archive')
    else:
        check(data['base']=='cb7bcc6642fae066e1d86c6b0ec5fc434b0ecfa6','R6 base')
        check(data['prior_zip_sha256']=='52d138d35b765677ab09c04b2c8482494f5b3ea68fcc99ae79665dc68ea5e8cf',
              'R6 archive')
    record = GPU/'evidence/run007'
    baseline = load(record/'dsi.json')['control_function_bytes']
    check(symbols(ROOT/'evidence/R6-R02-17226332201/display-readelf-symbols.txt')==baseline,'baseline')
    gmm(ROOT)
    fresh = load(record/'actions.json')['runs']
    check(fresh and fresh==[r for r in data['actions'] if r['stage'].startswith('R7-')],'runs')
    from stack_review import review
    evidence = {}
    check([(r['stage'],r['conclusion']) for r in fresh]==[
          ('R7-R01','success'),('R7-F02','failure'),('R7-F03','success')],'R7 attempts')
    for run in fresh:
        stage = run['stage']
        directories = [ROOT/'evidence'/(stage+'-'+str(a['id'])) for a in run['artifacts']]
        ev, = [p for p in directories if 'REF' in load(p/'manifest.json')]
        evidence[stage] = ev
        status = load(ev/'status.json')
        if stage=='R7-F02':
            check(not (ev/'components.json').exists() and status['outcome']['VM']=='failure'
                  and status['kernel']=='NOT REBUILT','F02 VM failure')
        ok = run['conclusion']=='success'
        check(status==run['qualification'] and status['stage']==stage and
              status['execution']==('PASS' if ok else 'FAIL'),'workflow result')
        if (ev/'components.json').exists():
            results = trials(ev,ok)
            check(results==load(record/(stage+'-components.json')),stage+' trials')
            print(stage, {k:v['status'] for k,v in results.items()},flush=True)
        if ok:
            out, = [p for p in directories if p!=ev]
            if stage in ('R7-F02','R7-F03'):
                from focus_check import inspect
                check(inspect(ev,None)==load(out/'userland.json')==load(ev/'userland.json'),'F evidence')
                check(status['kernel']=='NOT REBUILT' and status['steps']=={key:'0' for key in
                      ('installed-tools','userland-build','packages-unchanged','userland-port-tests')},
                      'F ledger')
                continue
            check(symbols(ev/'display-readelf-symbols.txt')==baseline,stage+' DSI')
            result = analyze(ev,out,ROOT/'evidence/R4-R03-17205613987',
                             ROOT/'evidence/R5-R02-17219831141',run['sha'],run['id'],run['attempt'])
            check((ev/'components.json').exists() and result==load(record/(stage+'.json')),stage)
    check(review(evidence['R7-R01'],evidence['R7-F03'])==load(record/'stack-check.json'),
          'component cross-check')
    print('F02 failure, F03 diagnostics and three common ELF digests verified')
    sp.run(PY+['-m','unittest','discover','-s',HERE,'-v'],cwd=ROOT,check=True)
    print('RUN007 evidence verified. Component failures remain failures. No device execution.')


if __name__=='__main__':
    replay()
