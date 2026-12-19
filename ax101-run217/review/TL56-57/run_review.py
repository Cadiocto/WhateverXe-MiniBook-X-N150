"""Replay the four frozen comparisons, or enforce all 24 cases on one candidate."""
import argparse,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
f56={'test_TL56_'+x for x in ('bound_other_subnet','bound_same_address',
    'selecting_then_new_ack','manual_third_after_ack','manual_third_no_reply',
    'manual_after_loss_auto_off','worker_link_loss')}
f57={'test_TL57_'+x for x in ('missing_after_confirmed','mismatch_after_confirmed',
    'missing_after_confirmed_manual_only','explicit_renew_missing','explicit_renew_mismatch',
    'worker_manual')}
young={'test_control_unknown_client_cold','test_control_foreign_agent_pending'}
hist={'1.4.9':young,'1.4.10':young,
    '1.4.11':{'test_control_unknown_client_cold','test_control_timeout_next'},
    '1.4.12':f56|f57}
def run(path,expected,version=None):
    if not (path/'manager.py').is_file():sys.exit('missing app/manager.py')
    p=subprocess.run([sys.executable,'-IB',str(HERE/'tests/replay.py'),str(path.resolve())],
             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120,encoding='utf-8')
    print(p.stdout,flush=True)
    records=[v[7:] for v in p.stdout.splitlines() if v.startswith('COUNTS ')]
    if len(records)!=1:return False
    r=json.loads(records[0])
    if version and not p.stdout.startswith('UNDER_TEST '+version+' '):return False
    return (r['total']==24 and not r['error'] and not r['skipped'] and len(r['fail'])==len(expected)
            and set(r['fail'])==expected and p.returncode==(1 if expected else 0))
arg=argparse.ArgumentParser(description=__doc__)
arg.add_argument('--app',type=Path,help='strict mode on a new app directory')
args=arg.parse_args()
if args.app:
    if not run(args.app,set()):sys.exit('CANDIDATE=HOLD')
    print('CANDIDATE=24/24. Requires full qualification and independent review.')
else:
    for version,expected in hist.items():
        if not run(HERE/('baseline-'+version),expected,version):sys.exit('UNEXPECTED RESULT '+version)
        print('BASELINE',version,24-len(expected),'pass',len(expected),'expected failures',flush=True)
    print('REPRODUCED HOLD. Historical negative tests matched. No installation approval.')
