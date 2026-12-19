"""Re-run the real inspect/seal entry points with independent copies of requests."""
from pathlib import Path
import os,json,shutil,subprocess as sp,sys,tempfile
from contract import GPU,require


def replay(ev=None,broken=None):
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)
        ci=base/'gpu-n150/ci'
        for folder in ('ci','run006','run007','run008','run009','evidence/run007','evidence/run008','evidence/run009'):
            shutil.copytree(GPU/folder,base/'gpu-n150'/folder)
        e,out=base/'evidence',base/'outputs'
        if ev:
            shutil.copytree(ev,e)
            shutil.copy(e/'request.json',ci/'request.json')
            for n in ('status.json','STATUS.txt','manifest.json','SHA256SUMS.txt',
                      'r8-review.json','r9-review.json','inspection-error.json'):
                (e/n).unlink(missing_ok=True)
        else:
            e.mkdir()
            for dest in (e,ci):
                (dest/'request.json').write_text('{"stage":"R9-U01","scope":"UNIFIED"}')
            (e/'guest.exit').write_text('stack-complete\t0\n')
            (e/'steps.tsv').write_text('installed-tools\t0\nstack-build\t0\npackages-unchanged\t0\n')
            (e/'hosted.tsv').write_text('stack-controls\t0\n')
        if broken=='missing':
            (e/'request.json').unlink()
        if broken=='trials':
            (e/'r8-trials.json').unlink(missing_ok=True)
        if broken=='fabricated':
            (e/'r8-trials.json').write_text('{}')
            out.mkdir()
            for dest in (out,e):
                (dest/'r9-review.json').write_text('{"failed":[],"scope":"UNIFIED","kernel":"NOT REBUILT"}')
        env=dict(os.environ,**{k+'_OUTCOME':'success' for k in ('PREPARE','VM','HOSTED','INSPECT')})
        for name in ('inspect_elf.py','seal.py'):
            if name=='seal.py' and broken=='fabricated':
                (e/'inspection-error.json').unlink(missing_ok=True)
                for dest in (out,e):
                    (dest/'r9-review.json').write_text('{"failed":[],"scope":"UNIFIED","kernel":"NOT REBUILT"}')
            if name=='seal.py' and broken=='tamper':
                (out/'r9-review.json').write_text('{}')
            result=sp.run([sys.executable,'-B',ci/name],cwd=base,env=env,text=True,capture_output=True)
            fail=bool(broken) and (name=='seal.py' or broken!='tamper')
            require(result.returncode==int(fail) and 'Traceback' not in result.stderr+result.stdout,
                    name+' '+str(result.returncode)+' '+result.stderr+' '+result.stdout[:300])
            if name=='inspect_elf.py' and broken=='missing':
                require(result.stderr.strip()=='inspection FAIL REQUEST_MISSING · evidence/request.json','TL-GPU-002')
        status=json.loads((e/'status.json').read_text())
        if broken:
            require(status['execution']=='FAIL' and not (out/'manifest.json').exists(),'false success')
            if broken=='missing':
                require(status['error']=='REQUEST_MISSING','missing cause')
        else:
            require(status==json.loads((ev/'status.json').read_text()) and status['execution']=='PASS','status')
            file='r8-review.json' if status['stage'].startswith('R8-') else 'r9-review.json'
            require((ev/file).read_bytes()==(out/file).read_bytes(),'changed review')
        sp.run(['sha256sum','-c','--strict','--quiet','SHA256SUMS.txt'],cwd=e,check=True)
        return status['execution']


def historical(root):
    ev,=[p for p in (root/'evidence').glob('R8-S10-*') if (p/'status.json').is_file()]
    require((ev/'request.json').read_bytes()==(GPU/'evidence/run009/R8-S10-request.json').read_bytes(),'S10')
    for error in (None,'missing'):
        print('R8-S10',error or 'positive',replay(ev,error),'expected, checksums valid')


if __name__=='__main__':
    historical(Path(sys.argv[1]))
