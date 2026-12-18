"""Private synthesis from pinned RUN007 trees and the corresponding IPS recipes."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run007'))
import focus_stage
import stage

DEPS = json.loads((HERE/'deps.json').read_text())
for key in ('portx','portmesa'):
    stage.SUBSETS[key] = sorted(set(stage.SUBSETS[key]+[
        str(Path(v['recipe']).parent) for v in DEPS.values() if v['repo']==key]))


def verify_recipes(root):
    for name,pin in DEPS.items():
        data = (root/pin['repo']/pin['recipe']).read_bytes()
        blob = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        if pin['blob']!=blob or ('sha256:'+pin['sha256']).encode() not in data:
            raise ValueError(name+' recipe mismatch')


def prepare(root,evidence):
    focus_stage.prepare(root,evidence)
    verify_recipes(root)
    records = {}
    for key,pin in DEPS.items():
        try:
            raw = focus_stage.fetch(pin['url'])
        except sp.CalledProcessError as e:
            records[key] = dict(status='UNAVAILABLE',rc=e.returncode)
            continue
        if hashlib.sha256(raw).hexdigest()!=pin['sha256']:
            raise ValueError(key+' digest')
        tmp = root/(key+'.dist')
        tmp.write_bytes(raw)
        with tarfile.open(tmp) as tar:
            for item in tar:
                if Path(item.name).parts[:1]!=(pin['root'],):
                    raise ValueError(key+' root '+item.name)
                tar.extract(item,root,filter='data')
        tmp.unlink()
        records[key] = dict(status='PINNED',**pin)
        print('R8 checked',key,pin['sha256'],flush=True)
    (evidence/'r8-inputs.json').write_text(json.dumps(records,indent=2)+'\n')


if __name__=='__main__':
    prepare(*map(Path,sys.argv[1:]))
