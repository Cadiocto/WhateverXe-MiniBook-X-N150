"""Reconstruct RUN011 from the reverse patch, then verify every RUN012 tree."""
import sys,subprocess as sp,os,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run011'))
import git11
from git11 import sha,read,require,MANIFEST,inside,REPO,BRANCH
BASE='a40a4ea9d5807eb0521639d48c67463cc0d875b2'
BASE_TREE='d75e05beb88b828e806740dee1b4a3fdd888075b'
PRIOR='6ff8f8bdfe3551fc8a279fbd7b627cd9a05429fa60324be83091051b939fe024'
ASSIGNMENT='8fb6c0461f489e8863c589f77b66d4715f5d78c89070cde30907d27c9e42fe93'
REPORT='gpu-n150/evidence/run012/actions.json'
DELTA='changes/from-RUN011.patch'
TL='history/GPU-RUN011-REVIEW-RUN012-RU.zip'


def create(source,prior,out):
    return git11.create(source,prior,out,spec=sys.modules[__name__])


def replay(root,prior):
    prior.mkdir()
    manifest=root/'history/RUN011-manifest.json'
    shutil.copyfile(manifest,prior/MANIFEST)
    data=read(root/MANIFEST)
    for n,r in data['files'].items():
        require(n==str(Path(n)) and not Path(n).is_absolute() and '..' not in Path(n).parts,'relative name')
        if not inside(n):continue
        p=prior/n
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes((root/n).read_bytes())
        p.chmod(int(r['mode'][-3:],8))
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
    sp.run(['git','apply','-R','--whitespace=nowarn',root/DELTA],check=True,cwd=prior,env=env)
    source=read(manifest)
    require(set(p.relative_to(prior).as_posix() for p in prior.rglob('*') if p.is_file())==
            {n for n in source['files'] if inside(n)}|{MANIFEST},'base inventory')
    return git11.replay(root,prior,spec=sys.modules[__name__])
