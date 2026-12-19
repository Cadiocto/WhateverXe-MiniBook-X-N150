"""Inventory of official repositories. Never execute, install or trust a fetched package."""
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, re, subprocess as sp, sys, tarfile, io
from pathlib import Path
from urllib.parse import quote

GPU=Path(__file__).resolve().parents[1]
OWNER=json.loads((GPU/'evidence/run011/owner.json').read_text())['versions']
ROOT='https://pkg.openindiana.org/hipster/'
DDX='https://www.x.org/releases/individual/driver/'
PACKAGES=('system/header','system/kernel','system/kernel/platform',
          'consolidation/osnet/osnet-incorporation','developer/build/onbld')

def fetch(url):
    p=sp.run(['curl','-fsSL','--proto','=https','--proto-redir','=https',
              '--max-filesize','100000000','--connect-timeout','12','--max-time','65',
              '--retry','1',url],capture_output=True)
    if p.returncode:
        raise ValueError(f'curl rc={p.returncode} '+p.stderr.decode(errors='replace')[-240:])
    return p.stdout

def wanted(name):
    return name in PACKAGES or any(k in name for k in
        ('mate-session','mate-panel','/marco','/caja','xorg-input-mouse','libxpresent'))

def collect(root,ev):
    root.mkdir(exist_ok=True,parents=True)
    dest=ev/'sources11'
    dest.mkdir()
    rows={}
    def read(key,url,handler):
        rec=rows[key]=dict(url=url)
        try:
            b=fetch(url)
            rec.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
            handler(key,b,rec)
        except Exception as err:
            rec['error']=str(err)[:360]
    def ddx(key,b,r):
        with tarfile.open(fileobj=io.BytesIO(b),mode='r:xz') as t:
            for n in ('COPYING','src/Makefile.am','configure.ac'):
                (dest/(key+'-'+n.split('/')[-1])).write_bytes(t.extractfile(key+'/'+n).read())
            r['members']=[p.name for p in t if '/src/' in p.name]
    def catalog(key,b,r):
        d=json.loads(b)['openindiana.org']
        selected={}
        for name,versions in d.items():
            if wanted(name):
                selected[name]=[e['version'] for e in versions if '.23344:' in e['version']
                                or '.23356:' in e['version'] or e is versions[-1]]
        r['selected']=selected
    def manifest(key,b,r):
        fmri=next(l for l in b.decode().splitlines() if l.startswith('set name=pkg.fmri '))
        (dest/(key+'.p5m')).write_bytes(b)
        r['identity']=fmri
    def batches(tasks):
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda x:read(*x),tasks))
    tasks=[(k,DDX+k+'.tar.xz',ddx) for k in ['xf86-input-mouse-1.9.5','xf86-input-keyboard-1.9.0']]
    bases=(ROOT,ROOT+'openindiana.org/')
    batches(tasks+[('catalog'+str(i),u+'catalog/1/catalog.base.C',catalog) for i,u in enumerate(bases)])
    pairs=set(OWNER.items())
    for r in rows.values():
        for name,versions in r.get('selected',{}).items():
            for v in versions:
                if '.23344:' in v or name not in PACKAGES or name=='system/header':
                    pairs.add((name,v))
    def request(n,v,i):
        return (n.replace('/','_')+'-'+v.split(':')[0].split('.')[-1]+'-'+str(i),
                bases[i]+'manifest/0/'+quote(n+'@'+v,safe=''),manifest)
    batches([request(*pair,0) for pair in sorted(pairs)])
    batches([request(*p,1) for p in sorted(pairs) if 'error' in rows[request(*p,0)[0]]])
    (ev/'remote11.json').write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
    print('independent provenance results',[(k,v.get('error','read')) for k,v in rows.items()])

def guest(ev):
    import glob,os,shutil
    cols={}
    for name in ('dbus-run-session','dbus-launch','dbus-daemon','mate-session','marco','mate-panel','caja',
                 'xauth','xprop','xwininfo','xmodmap','xkbcomp','Xorg','elfedit'):
        cols[name]=shutil.which(name)
    for name in ('xpresent','xcb-present','xcb-xfixes','xcb','hal','dbus-1','gtk+-3.0','x11','xtst','xkbfile'):
        p=sp.run(['pkg-config','--modversion',name],capture_output=True,text=True)
        cols['pc-'+name]=dict(rc=p.returncode,out=p.stdout,err=p.stderr)
    for key in ('/usr/include/xcb/*','/usr/include/X11/extensions/*','/usr/lib/*/lib*resent*',
                '/usr/lib/xorg/modules/input/*','/usr/include/sys/*vuid*'):
        cols[key]=sorted(glob.glob(key))
    for k in ('/usr/include/xcb/present.h','/usr/include/X11/extensions/Xpresent.h',
              '/usr/include/sys/vuid_event.h'):
        if Path(k).is_file():
            shutil.copyfile(k,ev/Path(k).name)
    p=sp.run(['pkg','list','--no-refresh','-afv',*PACKAGES,'*mate-session*','*mate-panel*','*/marco','*/caja'],
             capture_output=True,text=True,timeout=140)
    cols['catalog_cache']=dict(rc=p.returncode,errors=p.stderr,rows=[x for x in p.stdout.splitlines()
         if re.search(r'\.233(44|56):|/(mate-session|mate-panel|marco|caja)',x)])
    (ev/'guest11.json').write_text(json.dumps(cols,indent=2,sort_keys=True)+'\n')

def validate(ev):
    rows=json.loads((ev/'remote11.json').read_text())
    vm=json.loads((ev/'guest11.json').read_text())
    if not ('pc-xcb-present' in vm and 'mate-session' in vm and 'catalog0' in rows and
            all(n.replace('/','_')+'-23344-0' in rows for n in OWNER)
            and all(('error' in r or len(r['sha256'])==64) for r in rows.values())
            and (ev/'packages-before.txt').read_bytes()==(ev/'packages-after.txt').read_bytes()
            and b'23356:' in (ev/'packages-before.txt').read_bytes()):
        raise ValueError('incomplete inventory')
    return dict(coverage='INVENTORY ONLY',runtime_abi='UNVERIFIED',hardware='NOT TESTED',
                sources=len(rows),errors=[k for k,v in rows.items() if 'error' in v])

if __name__=='__main__':
    if sys.argv[1]=='collect':
        collect(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='guest' and sys.platform.startswith('sunos'):
        guest(Path(sys.argv[2]))
    elif sys.argv[1]=='inspect':
        out=Path('outputs')
        out.mkdir(exist_ok=True)
        summary=validate(Path('evidence'))
        print(summary)
        (out/'inventory.json').write_text(json.dumps(summary,indent=2)+'\n')
    else:
        sys.exit(1)
