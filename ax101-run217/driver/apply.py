"""Last, exact delta over the RUN216 generation, followed by canonical replay."""
from pathlib import Path
import hashlib,sys,json,subprocess
root=Path(sys.argv[1]).resolve()
d=Path(__file__).resolve().parent
p=d/'run217.patch'
m=json.loads((d/'source.json').read_text())
def h(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def check(k):
    for path,sha in m[k].items():
        if h(root/path)!=sha:
            raise ValueError(k+' '+path+' '+h(root/path))
        print(k,path,sha)
if h(p)!=m['patch']:
    raise ValueError('patch digest')
check('before')
for arg in (['--check'],[]):
    subprocess.run(['git','apply','--whitespace=nowarn']+arg+[str(p)],cwd=root,check=True)
check('after')
iwx=root/'src/ports/wifi/iwx'
for arg in (['--update'],[],[]):
    subprocess.run(['bash','./gen-illumos-src.sh']+arg,cwd=iwx,check=True)
    check('after')
print('RUN217_TWO_GENERATIONS=PASS')
