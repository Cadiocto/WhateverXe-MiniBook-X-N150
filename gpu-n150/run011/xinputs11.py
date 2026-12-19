"""Xvfb needs the X11 source set, two Git trees and no Mesa or virtual DDX."""
import hashlib,io,json,sys,tarfile,subprocess as sp
from pathlib import Path
from git11 import read,require

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run010'))
import inputs10 as x

BASE=x.URL
SERVER='xorg-server-21.1.25'
MACROS='util-macros-1.20.2'
TREES={'ninja','portx'}


def pins():
    p={v['root']:(v['url'],v['sha256']) for v in x.inputs.DEPS.values() if v['repo']=='portx'}
    sub,digest=x.PINS[x.XKB]
    p[x.XKB]=(BASE+sub+x.XKB+'.tar.xz',digest)
    p[MACROS]=(BASE+'util/'+MACROS+'.tar.xz',x.inputs.focus_stage.EXTRA[MACROS])
    url,digest=x.inputs.stage.DIST[SERVER]
    p[SERVER]=(url+SERVER+'.tar.xz',digest)
    return p


def locations(url):
    name=url.rsplit('/',1)[1]
    result=x.inputs.mirrors(url)
    if url.startswith(BASE):
        tail=url[len(BASE):]
        result.extend(prefix+tail for prefix in (
            'https://mirrors.kernel.org/xorg/individual/',
            'https://ftp.gwdg.de/pub/x11/x.org/pub/individual/',
            'https://www.x.org/archive/individual/'))
    if name==SERVER+'.tar.xz':
        result.extend(prefix+name for prefix in (
            'https://sources.buildroot.net/xserver_xorg-server/',
            'https://distfiles.macports.org/xorg-server/',
            'https://ftp.osuosl.org/pub/blfs/conglomeration/xorg-server/'))
    return result


def acquire(url,digest,log,fetch=sp.check_output):
    for source in locations(url):
        try:
            raw=fetch(['curl','--proto','=https','--proto-redir','=https','--connect-timeout','9',
                       '--max-time','110','--retry','1','-fsSL',source])
        except sp.CalledProcessError as e:
            log.append(dict(url=source,error=e.returncode))
            continue
        actual=hashlib.sha256(raw).hexdigest()
        log.append(dict(url=source,sha256=actual))
        require(actual==digest,'digest '+source)
        return raw
    raise ValueError('no source '+url)


def prepare(root,ev):
    from concurrent.futures import ThreadPoolExecutor
    root.parent.mkdir(parents=True,exist_ok=True)
    x.inputs.stage.stage(root,ev/'component-sources.json',only=TREES)
    x.inputs.verify_recipes(root,repo='portx')
    logs={name:[] for name in pins()}
    def stage(item):
        name,(url,digest)=item
        raw=acquire(url,digest,logs[name])
        with tarfile.open(fileobj=io.BytesIO(raw)) as t:
            for m in t:
                require(Path(m.name).parts[:1]==(name,),'root '+m.name)
                t.extract(m,root,filter='data')
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(stage,pins().items()))
    finally:
        (ev/'x11-downloads.json').write_text(json.dumps(logs,indent=2)+'\n')
    (ev/'r10-rules.json').write_text(json.dumps(x.rules(root/x.XKB),indent=2)+'\n')
    verify(ev)


def verify(ev):
    m=read(ev/'component-sources.json')
    require(set(m)==TREES and all(m[k]['revision']==x.inputs.stage.PINS[k]['sha'] and
            m[k]['tree']==x.inputs.stage.TREES[k] for k in TREES),'source trees')
    logs=read(ev/'x11-downloads.json')
    require(logs.keys()==pins().keys(),'source inventory')
    for key,(url,digest) in pins().items():
        history=logs[key]
        require(history and [row['url'] for row in history]==locations(url)[:len(history)] and
                history[-1].get('sha256')==digest and all(row.get('error') for row in history[:-1]),key)
