"""AX101 TL60 independent review. Offline, trusted payload, disposable non-root account."""
import hashlib,sys,zipfile,tempfile,importlib.util,argparse,json,subprocess
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
KIT=ROOT/'reference/AX101-RUN217-RC5-TL57-TEAMLEAD-REVIEW-HOLD.zip'
PIN='992a511d3f1115cf0be7946c3da62fbb76192892d34bd993f01bdb9d7a2cd0cb'
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def load(path):
    spec=importlib.util.spec_from_file_location('reference_tl57',path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
def setup(t):
    require(sha(KIT)==PIN,'wrong previous task')
    kit=t/'previous'
    with zipfile.ZipFile(KIT) as z:
        require(z.testzip() is None,'reference CRC')
        z.extractall(kit)
    for line in (kit/'SHA256SUMS').read_text('utf-8').splitlines():
        digest,name=line.split('  ',1)
        require(sha(kit/name)==digest,'mismatch '+name)
    tools=load(kit/'check.py')
    return tools.setup(t)
def run(tools,t,out,name,app,suite):
    dest=out/(name+'-'+suite+'.log')
    p=subprocess.run([sys.executable,'-IB',str(ROOT/'tests'/(suite+'.py')),str(t/'model'),str(app)],
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',timeout=200)
    dest.write_text(p.stdout,encoding='utf-8')
    data=[json.loads(line) for line in p.stdout.splitlines() if line.startswith('{')]
    totals=tools.result(p.stdout,'TOTAL ')
    failed=[x['id'] for x in data if x['result']=='FAIL']
    defined=json.loads((ROOT/'tests'/('ids-'+suite+'.json')).read_text())
    require([x['id'] for x in data]==defined and len(defined)==len(set(defined))==totals['total'],name+' missing cases')
    require(not totals['errors'] and all(x['result'] in ('PASS','FAIL') for x in data),name+' test error')
    require(failed==totals['fail'] and p.returncode==(1 if failed else 0),name+' status disagreement')
    print(name,suite,len(data)-len(failed),'/',len(data),'failed',len(failed),flush=True)
    return data
def history(name,rows):
    # Observed outcomes, not a normative test oracle for future releases.
    expected=json.loads((ROOT/'tests'/'history.json').read_text())[name]
    actual={x['id']:x['why'] for x in rows if x['result']=='FAIL'}
    require(expected==actual,'different results for '+name)
    if name=='1.4.14':
        bad=[r for r in rows if r['result']=='FAIL']
        require(len(bad)==12 and all(r['initial'] and r['receipt'] and not r['auto'] and not r['final']
            and r['event']=='client_unknown' and not r['steps'] for r in bad),'different TL60 symptoms')
def start():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--history',action='store_true')
    ap.add_argument('--app',type=Path)
    ap.add_argument('--installer',type=Path)
    ap.add_argument('--out',required=True,type=Path)
    a=ap.parse_args()
    if a.history==bool(a.app or a.installer):ap.error('choose --history or --app and/or --installer')
    a.out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as d:
        t=Path(d)
        tools=setup(t)
        if a.history:
            apps={'1.4.13':t/'previous'/'baseline-1.4.13','1.4.14':ROOT/'baseline-1.4.14'}
        else:
            apps={}
            if a.app:apps['source']=a.app.resolve()
            if a.installer:apps['installer']=tools.extract_app(a.installer,t/'app')
        same=True
        if not a.history and len(apps)==2:
            same=tools.files(apps['source'])==tools.files(apps['installer'])
            print('APP_MATCH',same,flush=True)
        passed=same
        for name,folder in apps.items():
            (a.out/(name+'-files.json')).write_text(json.dumps(tools.files(folder),sort_keys=True,indent=2)+'\n')
            rows=run(tools,t,a.out,name,folder,'transitions')
            if a.history: history(name,rows)
            else: passed=all(x['result']=='PASS' for x in rows) and passed
        if a.history:
            print('HISTORY_REPRODUCED. Historical failures confirmed. No approval.')
            return 0
        print('FOCUSED_PASS. Independent review still required.' if passed else 'HOLD')
        return 0 if passed else 1
if __name__=='__main__':
    try: sys.exit(start())
    except Exception as e:
        print('CHECK_ERROR',str(e),file=sys.stderr)
        sys.exit(2)
