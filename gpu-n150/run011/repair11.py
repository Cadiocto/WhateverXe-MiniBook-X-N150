"""Private Xvfb experiment only. No package install, no modification of N02."""
from pathlib import Path
import concurrent.futures as cf
import hashlib,io,json,os,re,shutil,subprocess as sp,sys,tarfile,traceback
import ips11,sources11
from git11 import sha,read,require,oid

HERE=Path(__file__).resolve().parent
CAJA='caja-1.28.1'
PIN='e82d6eb22a07bd87d9abe801276ca48ac926bc02ea5005bfd65eb022764f9b2e'
ORIGINAL='0d0c034a37d0109a1991c1ef483292ece9b22f27'
URLS=[s+CAJA+'.tar.xz' for s in (
    'https://github.com/mate-desktop/caja/releases/download/v1.28.1/',
    'https://pub.mate-desktop.org/releases/1.28/',
    'https://distfiles.macports.org/caja/')]
SDK=('library_desktop_mate_mate-desktop','library_libnotify','library_desktop_startup-notification',
     'gnome_config_dconf')
RULE=r'usr/(?:include/(?:mate-desktop-2.0|libnotify|startup-notification-1.0|dconf)/[a-zA-Z0-9_./-]+[.]h|lib/amd64/pkgconfig/(?:mate-desktop-2.0|libnotify|dconf|libstartup-notification-1.0)[.]pc)'


def sdk(ev):
    pins=read(HERE/'desktop-fmri.json')
    rows={}
    for k in SDK:
        m=ev/'manifests11'/(k+'.p5m')
        require(sha(m)==pins[k]['sha256'],'SDK manifest')
        for path,tags in ips11.files(m.read_text()):
            if re.fullmatch(RULE,path):rows['mate/'+path]=tags
    require(len([n for n in rows if n.endswith('.pc')])==4,'private pkg-config set')
    return rows


def collect(root,ev):
    tags=sdk(ev)
    def get(row):
        k,v=row
        b=ips11.payload(v)
        dest=root/k
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(b)
        return k,hashlib.sha256(b).hexdigest()
    with cf.ThreadPoolExecutor(4) as pool:
        import bindings11
        future=pool.submit(bindings11.collect,root,ev)
        hd=dict(pool.map(get,tags.items()))
        future.result()
    record=dict(headers=hd,attempts=[])
    try:
        for url in URLS:
            try:raw=sources11.fetch(url)
            except ValueError as exc:
                record['attempts'].append(dict(url=url,error=str(exc)))
                continue
            digest=hashlib.sha256(raw).hexdigest()
            record['attempts'].append(dict(url=url,sha256=digest))
            require(digest==PIN,'Caja release digest')
            (root/(CAJA+'.tar.xz')).write_bytes(raw)
            with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
                for m in tar:
                    require(Path(m.name).parts[:1]==(CAJA,),'Caja archive root')
                    tar.extract(m,root,filter='data')
            break
        else: raise ValueError('Caja source unavailable')
    finally:(ev/'caja-inputs.json').write_text(json.dumps(record,indent=2)+'\n')


def patch(text):
    old='g_signal_connect_object (desktop_icon_view, "middle_click",'
    require(text.count(old)==1 and 'icon_container = get_icon_container (desktop_icon_view);' in text
        and 'fm_desktop_icon_view_handle_middle_click (CajaIconContainer *icon_container,' in text,'Caja source')
    return text.replace(old,old.replace('desktop_icon_view','icon_container'))


def verify(ev):
    rec=read(ev/'caja-inputs.json')
    require(rec['headers'].keys()==sdk(ev).keys() and all(re.fullmatch('[a-f0-9]{64}',v)
            for v in rec['headers'].values()),'SDK inventory')
    log=rec['attempts']
    require(log and [v['url'] for v in log]==URLS[:len(log)] and log[-1].get('sha256')==PIN
            and all('error' in v for v in log[:-1]),'Caja input')
    return rec


def setup(b,usr):
    ev=b.evidence
    base=b.base
    require(sys.platform.startswith('sunos') and base==Path('/var/tmp/oi-gpu.native/components')
            and usr==base/'mate/usr','private tree')
    records=verify(ev)
    for k,v in records['headers'].items():require(sha(base/k)==v,'SDK transfer')
    require(sha(base/(CAJA+'.tar.xz'))==PIN,'Caja transfer')
    path=base/CAJA
    source=path/'src/file-manager/fm-desktop-icon-view.c'
    require(oid(source.read_bytes())==ORIGINAL,'original Caja source')
    source.write_text(patch(source.read_text()))
    lib=usr/'lib/amd64'
    pc=lib/'pkgconfig'
    env=dict(b.env)
    env.update(PKG_CONFIG_PATH=str(pc)+':'+env['PKG_CONFIG_PATH'],
        LD_LIBRARY_PATH_64=str(lib)+':'+env['LD_LIBRARY_PATH_64'],CC='gcc',
        CFLAGS='-O1 -m64 -std=gnu11 -D__EXTENSIONS__ -D_POSIX_PTHREAD_SEMANTICS',
        CPPFLAGS='-I'+str(usr/'include')+' -I/usr/include/libxml2',
        LDFLAGS='-m64 -L'+str(lib)+' -Wl,-R'+str(lib),LIBS='-lm -lsocket -lnsl')
    for f in pc.glob('*.pc'):
        text=f.read_text()
        text=re.sub(r'(?m)^((?:prefix|libdir|exec_prefix|includedir)=)/usr(?=/|$)',r'\g<1>'+str(usr),text)
        f.write_text(text)
    result={'caja_patch':sha(source),'source_blob':ORIGINAL}
    with (ev/'repair11.log').open('w') as log:
        def run(folder,*cmd):
            print('$',*cmd,file=log,flush=True)
            sp.run(list(map(str,cmd)),cwd=folder,env=env,stdout=log,stderr=sp.STDOUT,check=True,timeout=650)
        # One copy of the main loop, provided by the original DSO. No ELF edits.
        for f in [usr/'bin/marco',lib/'libmarco-private.so.2']:
            symbols=sp.check_output(['/usr/gnu/bin/nm','-D','--defined-only',f],text=True)
            result[f.name]=[l for l in symbols.splitlines() if l.split() and
                            l.split()[-1].split('@')[0] in ('main','meta_quit','meta_restart','meta_session_init')]
        try:
            require(any(l.split()[-1].split('@')[0]=='main' for l in result['libmarco-private.so.2']),'no shared main')
            empty=base/'private_entry.c'
            empty.write_text('/* main and all callbacks are provided by libmarco-private. */\n')
            run(base,'gcc','-m64',empty,lib/'libmarco-private.so.2','-Wl,-R'+str(lib),'-o',base/'marco')
            run(base,'ldd','-r',base/'marco')
            shutil.copyfile(base/'marco',b.prefix/'bin/marco')
            result['marco_binary']=sha(base/'marco')
        except Exception as exc:
            traceback.print_exc(file=log)
            result['marco_error']=str(exc)
        try:
            run(path,'pkg-config','--cflags','--libs','mate-desktop-2.0','libnotify','gail-3.0')
            run(path,'./configure','--prefix='+str(usr),'--libdir='+str(lib),'--disable-wayland',
                '--disable-xmp','--disable-introspection','--disable-update-mimedb','--disable-icon-update',
                '--disable-gtk-doc','--disable-nls')
            for d in ['eel','libcaja-extension','mate-submodules','libcaja-private','src']:
                run(path/d,'gmake','-j3','V=1')
            exe=path/'src/.libs/caja'
            if not exe.exists():exe=path/'src/caja'
            require(exe.read_bytes()[:6]==b'\x7fELF\x02\x01','Caja ELF')
            run(path,'ldd','-r',exe)
            shutil.copyfile(exe,b.prefix/'bin/caja')
            result['caja_binary']=sha(exe)
        except Exception as exc:
            traceback.print_exc(file=log)
            result['caja_error']=str(exc)
            if (path/'config.log').exists():shutil.copyfile(path/'config.log',ev/'caja-config.log')
    (ev/'repair11.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def menu_actions(data):
    from xml.etree import ElementTree
    return {element.get('action') for element in ElementTree.fromstring(data).iter() if element.get('action')}


def menu_pair(source,installed,pin,digest):
    require(not source.is_symlink() and not installed.is_symlink(),'UI paths')
    current=installed.read_bytes()
    target=source.read_bytes()
    require(oid(target)==pin and hashlib.sha256(current).hexdigest()==digest,'UI identities')
    a=menu_actions(current)
    b=menu_actions(target)
    return dict(ips=digest,source=pin,selected=sha(source),ips_only=sorted(a-b),source_only=sorted(b-a))


def use_source_ui(root,usr,ev):
    # The unmodified IPS resources have already been copied for the IPS executable.
    # Only the locally compiled program uses its private prefix here.
    ledger=read(ev/'ips-transfer.json')['files']
    rows={}
    for rel,pin in read(HERE/'caja-ui.json').items():
        name=Path(rel).name
        source=root/CAJA/rel
        dest=usr/'share/caja/ui'/name
        info=menu_pair(source,dest,pin,ledger['mate/usr/share/caja/ui/'+name]['sha256'])
        rows[rel]=info
        shutil.copyfile(source,dest)
        require(sha(dest)==info['selected'],'Caja UI transfer')
        dest.chmod(0o644)
    return rows


def verify_ui(rows,ledger):
    pins=read(HERE/'caja-ui.json')
    require(len(pins)==7 and rows.keys()==pins.keys(),'UI set')
    for rel,row in rows.items():
        name=Path(rel).name
        require(row['source']==pins[rel] and row['ips']==ledger['files']['mate/usr/share/caja/ui/'+name]['sha256']
                and re.fullmatch('[a-f0-9]{64}',row['selected']),'UI provenance')
    return {'Restore','Restore to','Snap Now','View Snap'} <= set().union(*(row['ips_only'] for row in rows.values()))
