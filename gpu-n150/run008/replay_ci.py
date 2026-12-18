"""Re-run the two CI entry points against accepted and broken F03 copies."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

GPU = Path(__file__).resolve().parents[1]


def verify(archive):
    ev, = [p for p in (archive/'evidence').glob('R7-F03-*') if (p/'status.json').is_file()]
    expected=(ev/'userland.json').read_bytes()
    for missing in (False,True):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            e=base/'evidence'
            ci=base/'gpu-n150/ci'
            for folder in ('ci','run006','run007','evidence/run007'):
                shutil.copytree(GPU/folder,base/'gpu-n150'/folder)
            shutil.copytree(ev,e)
            shutil.copy(e/'request.json',ci/'request.json')
            for n in ('status.json','STATUS.txt','manifest.json','SHA256SUMS.txt','userland.json'):
                (e/n).unlink()
            if missing:
                (e/'request.json').unlink()
            env=dict(os.environ,**{k+'_OUTCOME':'success' for k in ('PREPARE','VM','HOSTED','INSPECT')})
            for script in ('inspect_elf.py','seal.py'):
                res=sp.run([sys.executable,'-B',ci/script],cwd=base,env=env,text=True,capture_output=True)
                if res.returncode!=int(missing) or 'Traceback' in res.stderr+res.stdout:
                    raise ValueError(script+' unexpected exit '+str(res.returncode)+' '+res.stderr)
                if script=='inspect_elf.py' and missing and res.stderr.strip()!=(
                    'inspection FAIL REQUEST_MISSING · evidence/request.json'):
                    raise ValueError('missing inspector diagnostic')
            status=json.loads((e/'status.json').read_bytes())
            if missing:
                if status.get('execution')!='FAIL' or status.get('error')!='REQUEST_MISSING' or (
                        base/'outputs/manifest.json').exists():
                    raise ValueError('false success')
            elif status!=json.loads((ev/'status.json').read_bytes()) or (
                    base/'outputs/userland.json').read_bytes()!=expected:
                raise ValueError('F03 changed')
            sp.run(['sha256sum','-c','--strict','--quiet','SHA256SUMS.txt'],cwd=e,check=True)
            print('F03 replay',status['execution'],status.get('error','verified original ledger'),
                  'rc',res.returncode,'no traceback, checksums valid')


if __name__=='__main__':
    verify(Path(sys.argv[1]).resolve())
