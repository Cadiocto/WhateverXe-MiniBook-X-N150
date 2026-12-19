"""Focused auto-return / ordinary HTTPS replay. See 05-RETURN-RU.md."""
import argparse,sys,tempfile,json,zipfile,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from check import files,unpack_hold,extract_app,require,run
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--app',type=Path)
    parser.add_argument('--installer',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    arg=parser.parse_args()
    if arg.baseline==bool(arg.app or arg.installer): parser.error('use --baseline or --app and/or --installer')
    arg.out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        hold=Path(tmp)/'hold'
        unpack_hold(hold)
        apps={}
        if arg.baseline:
            apps={'1.4.'+str(i):hold/('baseline-1.4.'+str(i)) for i in (9,10,11,12)}
        else:
            if arg.app: apps['source']=arg.app.resolve()
            if arg.installer: apps['installer']=extract_app(arg.installer,Path(tmp)/'app')
            if len(apps)==2:
                require(files(apps['source'])==files(apps['installer']),'Python or tray mismatch')
        expected={f'C-{n}-{lease}-{outcome}' for n in ('A','B') for lease in ('BOUND','UNKNOWN')
                  for outcome in ('accessible','unreachable')}
        ok=True
        for key,app in apps.items():
            (arg.out/(key+'-files.json')).write_text(json.dumps(files(app),indent=2,sort_keys=True)+'\n')
            rc,log=run(arg.out,key+'-return',root/'tools/return_path.py',hold,app)
            rows=[json.loads(line) for line in log.splitlines() if line.startswith('{')]
            require(len(rows)==8 and {r['id'] for r in rows}==expected,'invalid run, inspect '+key+'-return.log')
            fail={r['id'] for r in rows if not r['passed']}
            require(rc==int(bool(fail)),'unexpected worker status')
            print(key,'selected',sum(r['selected'] for r in rows),'local',sum(r['local'] for r in rows),
                  'ordinary HTTPS attempted',sum(r['web']>0 for r in rows),'passed',8-len(fail),'/8',flush=True)
            if arg.baseline:
                require(all(r['version'].split()[0]==key and r['selected'] and r['policy'] for r in rows),'baseline policy/setup')
                red=expected if key=='1.4.9' else {k for k in expected if '-BOUND-' in k} if key=='1.4.12' else set()
                require(fail==red,'baseline failures differ')
                if key=='1.4.9':
                    require(all(r['local'] and r['web']==r['nss']==0 and r['probe']=='partial'
                            and r['first']=='internet' and r['last']=='unknown' for r in rows),'1.4.9 result')
                if key=='1.4.12':
                    require(all(not r['local'] and r['probe']=='not_run' for r in rows if r['id'] in red),'1.4.12 result')
            elif fail: ok=False
        print('HISTORICAL_RETURN_REPRODUCED' if arg.baseline else 'RETURN_CASES=PASS' if ok else 'RETURN_CASES=HOLD')
        return int(not ok)
if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,RuntimeError,zipfile.BadZipFile,subprocess.TimeoutExpired,KeyError) as e:
        print('CHECK_ERROR',e,file=sys.stderr)
        sys.exit(2)
