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
    # First two locations are also used in historical P04 and P06 logs.
    # Avoid retrying the same X.Org backend via different redirects.
    if name==x.XKB+'.tar.xz':
        result.extend(prefix+name for prefix in (
            'https://mirror.download.it/lfs/pub/blfs/12.3/Xorg/',
            'https://distro.ibiblio.org/tinycorelinux/16.x/aarch64/tcz/src/xkeyboard-config/',
            'https://ftp.osuosl.org/pub/blfs/12.3/Xorg/',
            'https://sources.buildroot.net/xkeyboard-config/',
            'https://distfiles.macports.org/xkeyboard-config/'))
    if name==SERVER+'.tar.xz':
        result.extend(prefix+name for prefix in (
            'https://cdn.netbsd.org/pub/pkgsrc/distfiles/',
            'https://ftp.jaist.jp/pub/pkgsrc/distfiles/',
            'https://fossies.org/linux/misc/legacy/',
            'https://mirror.aarnet.edu.au/slackware/slackware-current/source/x/x11/src/xserver/',
            'https://distcache.FreeBSD.org/ports-distfiles/xorg/',
            'https://mirror.download.it/lfs/pub/blfs/svn/Xorg/'))
    if name.startswith('xcb-util-errors-'):
        result.extend(prefix+name for prefix in (
            'https://sources.buildroot.net/xcb-util-errors/',
            'https://distfiles.macports.org/xcb-util-errors/'))
    if url.startswith(BASE):
        tail=url[len(BASE):]
        result.extend(prefix+tail for prefix in (
            'https://mirrors.kernel.org/xorg/individual/',
            'https://xorg.freedesktop.org/archive/individual/'))
    return list(dict.fromkeys(result))


def acquire(url,digest,log,fetch=sp.check_output):
    for source in locations(url):
        try:
            raw=fetch(['curl','--proto','=https','--proto-redir','=https','--connect-timeout','9',
                       '--max-filesize','20000000','--max-time','110','--retry','1','-fsSL',source])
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
            pending={name:pool.submit(stage,(name,pin)) for name,pin in pins().items()}
            failures=[]
            for name,task in pending.items():
                try:task.result()
                except Exception as exc:failures.append(name+': '+str(exc))
            require(not failures,'X11 inputs: '+', '.join(failures))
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
        expected=locations(url)
        require(0<len(history)<=len(expected) and
                history[-1]==dict(url=expected[len(history)-1],sha256=digest) and
                all(set(row)=={'url','error'} and row['url']==expected[i] and
                    type(row['error']) is int and row['error']!=0
                    for i,row in enumerate(history[:-1])),key)
