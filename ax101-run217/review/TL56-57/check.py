"""Offline advisory tests for AX101, never run INSTALL or ROLLBACK.
Use a trusted candidate in a disposable non-root test environment.
"""
import argparse,hashlib,io,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
REVIEW=ROOT/'reference'/'AX101-RUN217-RC5-TL55-TEAMLEAD-REVIEW-HOLD.zip'
PIN='24f74ed2c323e2b11dbcac268cf8589e0ebe149af1afe2d03dd5773bfac18a31'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def require(cond,text):
    if not cond: raise RuntimeError(text)
def unpack_hold(folder):
    data=REVIEW.read_bytes()
    require(sha(data)==PIN,'unexpected HOLD')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(z.testzip() is None,'HOLD CRC')
        z.extractall(folder)
    rows=(folder/'SHA256SUMS').read_text('utf-8').splitlines()
    require(len(rows)==98,'HOLD manifest')
    for line in rows:
        digest,name=line.split('  ',1)
        require(sha((folder/name).read_bytes())==digest,'HOLD mismatch '+name)
    print('HOLD=VERIFIED',len(rows),flush=True)
def extract_app(path,out):
    base='AX101-RUN217-Installer/app/'
    out.mkdir()
    with zipfile.ZipFile(path) as z:
        require(len(set(z.namelist()))==len(z.namelist()),'duplicate ZIP paths')
        total=0
        for info in z.infolist():
            if not info.filename.startswith(base) or info.is_dir(): continue
            name=info.filename[len(base):]
            total+=info.file_size
            require(total<=8*1024*1024 and name not in ('.','..','') and
                    '/' not in name and chr(92) not in name,'unexpected app layout')
            (out/name).write_bytes(z.read(info))
    return out
def files(folder):
    require((folder/'controller.py').is_file() and (folder/'manager.py').is_file(),'use an app/ directory')
    return {f.name:sha(f.read_bytes()) for f in folder.iterdir()
            if f.is_file() and (f.suffix=='.py' or f.name=='tray')}
def run(logdir,name,script,*args):
    p=subprocess.run([sys.executable,'-IB',str(script),*map(str,args)],
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',timeout=300)
    (logdir/(name+'.log')).write_text(p.stdout,encoding='utf-8')
    return p.returncode,p.stdout
def result(lines,key):
    found=[json.loads(line[len(key):]) for line in lines.splitlines() if line.startswith(key)]
    require(len(found)==1,'missing or duplicate '+key)
    return found[0]
def check(folder,app,name,logdir,baseline):
    hashes=files(app)
    (logdir/(name+'-files.json')).write_text(json.dumps(hashes,sort_keys=True,indent=2)+'\n')
    rc,data=run(logdir,name+'-independent',folder/'run_review.py','--app',app)
    stats=result(data,'COUNTS ')
    require(stats['total']==24 and not stats['error'] and not stats['skipped'],'independent test execution error')
    k=len(stats['fail'])
    if baseline:
        require(k==13 and sum(s.startswith('test_TL56_') for s in stats['fail'])==7
                and sum(s.startswith('test_TL57_') for s in stats['fail'])==6,'unexpected historical tests')
    require(rc==(1 if k else 0),'unexpected independent status')
    print(name,'independent',24-k,'/24',flush=True)
    rc,data=run(logdir,name+'-pairs',ROOT/'tools/pairs.py',folder,app)
    stats=result(data,'TOTAL ')
    rows=[json.loads(s) for s in data.splitlines() if s.startswith('{')]
    require(stats['total']==len(rows)==len(set(x['id'] for x in rows))==144,'bad scenario count')
    require(not stats['errors'] and all(x['result'] in ('FAIL','PASS') for x in rows),'scenario execution error')
    failed=[x['id'] for x in rows if x['result']=='FAIL']
    require(stats['fail']==failed and rc==(1 if failed else 0),'unexpected paired status')
    if baseline:
        require(set(failed)=={x['id'] for x in rows if x['id'].endswith(('.retain1','.restored0'))}
                and len(failed)==64,'different historical failure set')
    counts=Counter(x['group'] for x in rows)
    passed=Counter(x['group'] for x in rows if x['result']=='PASS')
    print(name,stats['app'],'variants',144-len(failed),'/144',flush=True)
    for group,n in sorted(counts.items()):
        print('  ',group,passed[group],'/',n)
    return k==0 and len(failed)==0
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',action='store_true',help='verify historical failures and 4 snapshots')
    parser.add_argument('--app',type=Path,help='trusted app/ source directory')
    parser.add_argument('--installer',type=Path,help='installer ZIP, read app/ only')
    parser.add_argument('--out',type=Path,required=True,help='new output directory')
    a=parser.parse_args()
    if a.baseline==bool(a.app or a.installer):parser.error('use --baseline or provide --app and/or --installer')
    a.out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as temp:
        t=Path(temp)
        hold=t/'hold'
        unpack_hold(hold)
        if a.baseline:
            rc,data=run(a.out,'history',hold/'run_review.py')
            require(rc==0 and 'REPRODUCED HOLD' in data,'historical comparison failed')
            check(hold,hold/'baseline-1.4.12','baseline',a.out,True)
            print('BASELINE_REPRODUCED. Historical HOLD only.')
            return 0
        apps={}
        if a.app: apps['source']=a.app.resolve()
        if a.installer: apps['installer']=extract_app(a.installer,t/'app')
        if len(apps)==2:
            require(files(apps['source'])==files(apps['installer']),'Python or tray payload differs from sources')
            print('APP_PYTHON_AND_LAUNCHER_MATCH',flush=True)
        ok=all([check(hold,path,name,a.out,False) for name,path in apps.items()])
        print('FOCUSED_CHECKS=PASS. Full qualification and review remain required.' if ok else 'CANDIDATE=HOLD')
        return 0 if ok else 1
if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,RuntimeError,zipfile.BadZipFile,subprocess.TimeoutExpired) as e:
        print('CHECK_ERROR',e,file=sys.stderr)
        sys.exit(2)
