"""Re-run the original 242 unit tests and count RUN010 separately."""
from pathlib import Path
import re,subprocess as sp,sys
GPU=Path(__file__).resolve().parents[1]


def suite():
    total=0
    for folder,count in [('run004',51),('run005',25),('ci',9),('run006',12),('run007',27),
                         ('run008',48),('run009',70),('run010',None)]:
        cmd=['test_ci.py','-v'] if folder=='ci' else ['-m','unittest','discover','-v']
        print('==',folder,flush=True)
        p=sp.run([sys.executable,'-B',*cmd],cwd=GPU/folder,
                 capture_output=True,text=True)
        print(p.stdout+p.stderr,flush=True)
        found=re.findall(r'^Ran (\d+) tests in ',p.stderr,re.M)
        if p.returncode or len(found)!=1 or not p.stderr.rstrip().endswith('OK'):
            raise ValueError('unexpected suite result '+folder)
        size=int(found[0])
        if count is None:
            if total!=242 or not size:raise ValueError('missing tests')
            print('previous',total,'new',size,'skipped 0')
        else:
            if size!=count:raise ValueError(folder+' test count drift')
            total+=size


if __name__=='__main__':
    suite()
