"""Run functional checks in an isolated Linux test machine as an ordinary user."""
import argparse, os, re, subprocess, sys
from pathlib import Path
if not __debug__ or os.getuid()==0 or sys.platform!='linux':
    sys.exit('Use a regular unprivileged user on Linux with Python assertions enabled.')
p=argparse.ArgumentParser()
p.add_argument('--app',type=Path,help='actual app directory of a candidate')
op=p.parse_args()
here=Path(__file__).resolve().parent
app=op.app.resolve() if op.app else here/'baseline-rc5'
assert (app/'manager.py').is_file() and (app/'reach.py').is_file()
baseline=op.app is None
expected={
 'handover':(14,{'test_TL50_route_after_drop','test_TL50_new_target_after_drop',
   'test_TL50_resolver_after_drop','test_TL50_driver_busy_after_drop',
   'test_TL50_target_expires_auto_disabled','test_TL52_mobile_rotated'}),
 'tls':(9,{'test_TL51_ordinary_line_only','test_TL51_two_empty_web_responses',
    'test_TL51_promised_payload_never_starts','test_TL51_control_line_only'})}
ok=True
for suite in ('handover','tls','refresh'):
    cmd=[sys.executable,'-IB',str(here/'tests'/('replay_'+suite+'.py')),
         str(here/'reference'),'--app',str(app)]
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                        timeout=100,text=True)
    data=proc.stdout
    print(data,flush=True)
    if suite=='refresh':
        good=proc.returncode==0 and data.count('visible ')==4
        if baseline:
            good=good and data.count('ip False pause failed blocked True')==4 and data.count("manual_renew steps ['drop', 'cache', 'start', 'ACK'] ready True")==4
        else:
            good=good and len(re.findall(r'^visible .* ready True$',data,re.M))==4
    else:
        n,red=expected[suite]
        bad=set(re.findall(r'^FAIL: (test_\S+)',data,re.M))
        good=(f'Ran {n} tests in' in data and 'ERROR:' not in data and 'skipped=' not in data and
          ((proc.returncode==1 and bad==red and f'FAILED (failures={len(red)})' in data) if baseline
           else (proc.returncode==0 and not bad and data.rstrip().endswith('OK'))))
    print('SUITE',suite,'matches_expected',good,flush=True)
    ok=ok and good
if not ok:
    sys.exit('Review expectations not met. Inspect the complete output.')
if baseline:
    print('REPRODUCED_RC5_HOLD 13 controls passed, 10 failures reproduced, 4 refresh variants')
else:
    print('CANDIDATE_EXTRA 23 methods passed, 4 refresh variants locally ready before manual renew')
