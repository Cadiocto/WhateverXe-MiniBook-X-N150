"""Private IPS payloads in the disposable builder, never a package transaction."""
from concurrent.futures import ThreadPoolExecutor
import gzip,hashlib,io,json,os,re,shutil,subprocess as sp,sys,tarfile
from pathlib import Path
from urllib.parse import quote
from sources11 import fetch,GPU,ROOT,DDX

prior=json.loads((GPU/'evidence/run011/remote11.json').read_text())
KERNEL=('kernel/amd64/genunix','kernel/fs/amd64/specfs','platform/i86pc/kernel/amd64/unix',
        'platform/i86pc/kernel/misc/amd64/gfx_private')
DESKTOP=('mate-session','marco','mate-panel','caja')
NEED=('library/desktop/libwnck','library/desktop/mate/libmateweather',
      'library/desktop/mate/mate-desktop','library/desktop/mate/mate-menus',
      'library/desktop/startup-notification','library/desktop/xdg/libcanberra',
      'library/libgtop','library/libnotify','system/library/dbus/dbus-x11',
      'x11/library/libxpresent','desktop/mate/mate-settings-daemon',
      'library/desktop/mate/gsettings-desktop-schemas','desktop/mate/mate-menus')
def sha(b):
    return hashlib.sha256(b).hexdigest()

def files(raw):
    for line in raw.splitlines():
        if line.startswith('file '):
            digest=line.split()[1]
            path=re.search(r' path=([^ ]+)',line)[1]
            tag=re.search(r' pkg.content-hash=file:sha512t_256:([a-f0-9]{64})',line)
            if not (re.fullmatch('[a-f0-9]{40}',digest) and tag and not path.startswith('/')
                    and '..' not in Path(path).parts):
                raise ValueError('IPS action '+path)
            yield path,dict(sha1=digest,sha512_256=tag[1])

def payload(tags):
    for prefix in ('file/1/','file/0/'):
        try:
            b=fetch(ROOT+prefix+tags['sha1'])
            if b[:2]==b'\x1f\x8b':b=gzip.decompress(b)
            if not all(hashlib.new(k,b).hexdigest()==v for k,v in tags.items()):
                raise ValueError('wrong IPS payload digest')
            return b
        except Exception as e:
            err=str(e)
    raise ValueError(err)

def desktop_file(path,extended=False):
    if extended and path in ('usr/libexec/mate/notification-area-applet',
            'usr/share/dbus-1/services/org.mate.panel.applet.NotificationAreaAppletFactory.service'):
        return True
    if extended and re.fullmatch(r'usr/(?:libexec/mate/mate-[-a-z0-9]+|share/(?:mate-session-manager/[^/]+|'
                                 r'applications/marco.desktop|mate-panel/[^/]+/[^/]+|marco/[^/]+/[^/]+))',path):
        return True
    return (re.fullmatch(r'usr/bin/(?:mate-[-a-z0-9]+|marco|caja|dbus-launch)',path) or
            re.fullmatch(r'usr/lib/(?:amd64/)?(?:lib[^/]+\.so\.[0-9.]+|mate-[-a-z0-9]+)',path) or
            re.fullmatch(r'usr/share/(?:glib-2.0/schemas/[^/]+\.xml|mate-panel/(?:layouts|applets)/[^/]+|'
                         r'mate-session/[^/]+|applications/(?:mate|caja|marco)[^/]*\.desktop)',path))

def resources(path):
    return bool(re.fullmatch(r'usr/share/(?:themes/Raleigh/metacity-1/[\w.-]+|'
         r'caja/(?:ui/[\w.-]+[.]xml|[\w.-]+[.]css))',path))


def package(root,ev,records,*,sdk=False,with_ui=False):
    root.mkdir(exist_ok=True,parents=True)
    data=ev/'manifests11'
    data.mkdir()
    ledger={'manifests':{},'files':{},'links':{},'errors':{}}
    def obtain(pair):
        name,row=pair
        try:
            b=fetch(row['url'])
            if row.get('sha256',sha(b))!=sha(b): raise ValueError('manifest pin')
            text=b.decode()
            identity=next(v.split('value=')[1] for v in text.splitlines() if v.startswith('set name=pkg.fmri '))
            if identity!=row['identity']:raise ValueError(identity)
            (data/(name+'.p5m')).write_bytes(b)
            ledger['manifests'][name]=dict(identity=identity,url=row['url'],sha256=sha(b))
        except Exception as e:
            ledger['errors'][name]=str(e)
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(obtain,records.items()))
    todo={}
    for name in sorted(ledger['manifests']):
        text=(data/(name+'.p5m')).read_text()
        if '23344' in name or '23356' in name:
            if name.startswith('system_kernel'):
                for path,tags in files(text):
                    if path in KERNEL:todo['reference/'+path]=tags
            if name.startswith('system_header'):
                (root/(name+'.json')).write_text(json.dumps(dict(files(text)),indent=2))
            continue
        for path,tags in files(text):
            if desktop_file(path,not sdk) or (with_ui and resources(path)):
                key='mate/'+path
                if key in todo and tags!=todo[key]:raise ValueError('ambiguous '+path)
                todo[key]=tags
        for path,target in re.findall(r'^link path=(usr/lib/(?:amd64/)?[^/ ]+) target=([^/\s]+)$',text,re.M):
            if target not in ('.','..'):
                ledger['links'][path]=target
    def download(pair):
        path,tags=pair
        try:
            blob=payload(tags)
            p=root/path
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(blob)
            p.chmod(0o755 if '/bin/' in path or '/libexec/' in path else 0o644)
            ledger['files'][path]=dict(**tags,sha256=sha(blob))
        except Exception as e:
            ledger['errors'][path]=str(e)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(download,todo.items()))
    for path,target in ledger['links'].items():
        p=root/'mate'/path
        src=p.with_name(target)
        if src.is_file() and not p.exists():
            shutil.copyfile(src,p)
    (ev/'ips-transfer.json').write_text(json.dumps(ledger,indent=2,sort_keys=True)+'\n')
    print('IPS',len(ledger['files']),'payloads, exceptions',list(ledger['errors'])[:15])

def inputs(root,ev):
    records={k:dict(url=v['url'],sha256=v['sha256'],identity=v['identity'].split('value=')[1])
             for k,v in prior.items() if '23344-' in k or (k.startswith('desktop_mate_') and 'extensions' not in k)}
    # P01 listed two rebuilds of 23356. Pin the actual installed timestamp.
    def add(k,name,v):
        records[k]=dict(url=ROOT+'manifest/0/'+quote(name+'@'+v,safe=''),
                        identity='pkg://openindiana.org/'+name+'@'+v)
    add('system_header-23356-installed','system/header','0.5.11,5.11-2026.0.0.23356:20261103T224252Z')
    catalog=json.loads(fetch(ROOT+'catalog/1/catalog.base.C'))['openindiana.org']
    for name in NEED:
        rows=catalog.get(name,[])
        if rows:
            add(name.replace('/','_'),name,rows[-1]['version'])
    package(root,ev,records,sdk=True)
    keys={}
    for name in ('xf86-input-keyboard-1.9.0.tar.bz2','xf86-input-keyboard-2.0.0.tar.xz'):
        try:
            b=fetch(DDX+name)
            with tarfile.open(fileobj=io.BytesIO(b)) as t:
                keys[name]=dict(sha256=sha(b),members=[x.name for x in t if '/src/' in x.name])
        except Exception as e:
            keys[name]=dict(error=str(e))
    (ev/'keyboard11.json').write_text(json.dumps(keys,indent=2)+'\n')

def desktop_env(base):
    usr=base/'mate/usr'
    return dict(PATH=str(usr/'bin')+':/usr/bin:/usr/sbin',LC_ALL='C',
                LD_LIBRARY_PATH_64=str(usr/'lib/amd64')+':'+str(usr/'lib'),
                XDG_DATA_DIRS=str(usr/'share')+':/usr/share')

def guest(root,ev):
    ledger=json.loads((ev/'ips-transfer.json').read_text())
    for name,row in ledger['files'].items():
        if sha((root/name).read_bytes())!=row['sha256']:raise ValueError(name)
    report={'programs':{},'providers':{},'sdk':{}}
    def capture(*cmd,env=None):
        p=sp.run(cmd,env=env,capture_output=True,timeout=140)
        return dict(rc=p.returncode,out=(p.stdout+p.stderr).decode(errors='replace'))
    for prog in DESKTOP:
        path=root/'mate/usr/bin'/prog
        if path.is_file():
            report['programs'][prog]=capture('ldd','-r',path,env=desktop_env(root))
    for name in KERNEL:
        path=root/'reference'/name
        if not path.is_file():continue
        row=report['providers'][path.name]=dict(sha256=sha(path.read_bytes()))
        for key,args in [('ctf',['ctfdump','-t']),('functions',['ctfdump','-f']),
                         ('relocs',['elfdump','-r']),('symbols',['elfdump','-s']),
                         ('elf',['elfdump','-e','-c']),('strings',['strings','-a'])]:
            if not shutil.which(args[0]):continue
            r=capture(*args,path)
            if key=='strings':
                r['out']='\n'.join(l for l in r['out'].splitlines() if re.search('illumos-|DEBUG|c893fd03ad',l))
            file=ev/(path.name+'-'+key+'.txt')
            file.write_text(r['out'])
            row[key]=dict(rc=r['rc'],lines=len(r['out'].splitlines()),sha256=sha(file.read_bytes()))
    a=root/'system_header-23344-0.json'
    b=root/'system_header-23356-installed.json'
    if a.exists() and b.exists():
        a,b=[json.loads(path.read_text()) for path in (a,b)]
        verified={}
        for name,tags in a.items():
            src=Path('/')/name
            if src.is_file() and tags==b.get(name):
                raw=src.read_bytes()
                if all(hashlib.new(k,raw).hexdigest()==v for k,v in tags.items() if k in hashlib.algorithms_available):
                    dest=root/'sdk'/name
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(raw)
                    verified[name]=sha(raw)
        (ev/'private-header.json').write_text(json.dumps(verified,indent=2)+'\n')
        report['sdk']=dict(installed=len(b),target=len(a),isolated_files=len(verified),
                           changed=sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k)),
                           missing=sorted(set(a)-set(verified)),algorithms=sorted(set(('sha1','sha512_256'))&hashlib.algorithms_available))
    (ev/'guest-ips.json').write_text(json.dumps(report,indent=2)+'\n')

def validate(ev):
    raw=json.loads((ev/'ips-transfer.json').read_text())
    report=json.loads((ev/'guest-ips.json').read_text())
    if not ((ev/'packages-before.txt').read_bytes()==(ev/'packages-after.txt').read_bytes()!=b''
            and set(report['providers'])=={Path(k).name for k in KERNEL} and report['sdk']['target']>1000
            and set(report['programs'])==set(DESKTOP)):
        raise ValueError('missing qualification inputs')
    for k in KERNEL:
        row=report['providers'][Path(k).name]
        if (row['sha256']!=raw['files']['reference/'+k]['sha256'] or row['elf']['rc'] or row['symbols']['rc']):
            raise ValueError(k)
    return dict(scope='IPS payloads and private desktop dependency inventory',
                sdk=report['sdk'],hardware='NOT TESTED',runtime_abi='UNVERIFIED',
                errors=raw['errors'],programs={k:r['rc'] for k,r in report['programs'].items()})

if __name__=='__main__':
    if sys.argv[1]=='collect':inputs(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='guest' and sys.platform.startswith('sunos'):guest(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='inspect':
        summary=validate(Path('evidence'))
        Path('outputs').mkdir(exist_ok=True)
        Path('outputs/inventory.json').write_text(json.dumps(summary,indent=2)+'\n')
        print(str(summary)[:500])
    else:sys.exit(1)
