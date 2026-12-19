"""Replay frozen comparisons or require all checks from a new application."""
import argparse,sys,subprocess,pathlib,json
HERE=pathlib.Path(__file__).resolve().parent
OLD={'test_TL55_first_bound','test_TL55_first_bound_delayed'}
REG={'test_TL53_'+s for s in ('fresh_C','gateway_mismatch','immediate_A','ip_without_gateway','late_A','late_C','late_auto_off','manual_only','worker_submit')}|{'test_TL54_'+s for s in ('hidden','visible','visible_auto_off')}
arg=argparse.ArgumentParser(description=__doc__)
arg.add_argument('--app',type=pathlib.Path,help='new extracted app/ directory, requires all 23 to pass')
opt=arg.parse_args()
def run(path,expected):
    cp=subprocess.run([sys.executable,'-IB',str(HERE/'tests/replay.py'),str(path.resolve())],
             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=140,encoding='utf-8')
    print(cp.stdout,flush=True)
    records=[v[7:] for v in cp.stdout.splitlines() if v.startswith('RESULT ')]
    if len(records)!=1:
        return False
    r=json.loads(records[0])
    return (r['tests']==23 and not r['errors'] and not r['skips'] and
            len(r['failed'])==len(expected) and set(r['failed'])==expected
            and cp.returncode==(1 if expected else 0))
if opt.app:
    if not (opt.app/'manager.py').is_file():sys.exit('missing application')
    if not run(opt.app,set()):sys.exit('CANDIDATE=HOLD')
    print('CANDIDATE=23/23, requires all earlier suites and independent review')
else:
    for version in ('1.4.9','1.4.10','1.4.11'):
        exp=OLD|REG if version=='1.4.11' else OLD
        if not run(HERE/('baseline-'+version),exp):
            sys.exit('UNEXPECTED RESULT '+version)
        print('BASELINE',version,23-len(exp),'pass',len(exp),'expected failures',flush=True)
    print('REPRODUCED HOLD. These are historical negative controls. No approval.')
