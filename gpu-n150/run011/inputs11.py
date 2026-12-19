"""Preserve X03 input pins and obtain the separate desktop and DDX inputs."""
from pathlib import Path
import io,json,sys,tarfile
import ips11
from sources11 import GPU,ROOT,DDX,quote,fetch
sys.path.insert(0,str(GPU/'run010'))
import inputs10

MOUSE='xf86-input-mouse-1.9.5'
KEYS='xf86-input-keyboard-1.9.0'
TARS={MOUSE:('.tar.xz','4fde8ae9b44352e2a208584c36528ee3ed13cf5fe4417208a9785daccefd9968'),
      KEYS:('.tar.bz2','f7c900f21752683402992b288d5a2826de7a6c0c0abac2aadd7e8a409e170388')}

def prepare(root,ev):
    inputs10.prepare(root,ev)
    log=[]
    for name,(ext,digest) in TARS.items():
        b=inputs10.inputs.acquire(DDX+name+ext,digest,log)
        with tarfile.open(fileobj=io.BytesIO(b)) as t:
            for m in t:
                if Path(m.name).parts[:1]!=(name,):raise ValueError(name)
                t.extract(m,root,filter='data')
    (ev/'ddx11.json').write_text(json.dumps(log,indent=2)+'\n')
    records=json.loads((GPU/'evidence/run011/ips11.json').read_text())['desktop_manifests']
    # Discover only the two confirmed missing system libraries. Freeze resolved FMRIs
    # and content digests for every selected payload in the build evidence.
    catalog=json.loads(fetch(ROOT+'catalog/1/catalog.base.C'))['openindiana.org']
    for name in ('library/tdb','gnome/config/dconf'):
        v=catalog[name][-1]['version']
        records[name.replace('/','_')]=dict(url=ROOT+'manifest/0/'+quote(name+'@'+v,safe=''),
                                             identity='pkg://openindiana.org/'+name+'@'+v)
    ips11.package(root,ev,records)

if __name__=='__main__':
    prepare(*map(Path,sys.argv[1:]))
