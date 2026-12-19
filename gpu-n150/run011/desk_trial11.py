"""A separate Xvfb experiment for the desktop. No rebuild or execution of the target."""
from pathlib import Path
import json,os,re,shlex,shutil,signal,stat,struct,subprocess as sp,sys,time
from git11 import sha,read,require
import ips11,desktop11

HERE=Path(__file__).resolve().parent
GPU=HERE.parent
ROOT=Path('/var/tmp/oi-gpu.native/components')
PINS=read(HERE/'desktop-fmri.json')
PROBES=read(GPU/'evidence/run011/N02-native.json')['ddx_imports']
LIBS=('libc.so.1','libdevinfo.so.1','libm.so.2')
LAYOUT="""[Toplevel top]
expand=true
orientation=top
size=28

[Object notification-area]
object-type=applet
applet-iid=NotificationAreaAppletFactory::NotificationArea
toplevel-id=top
position=10
panel-right-stick=true
locked=true
"""


def collect(root,ev):
    import xinputs11
    xinputs11.prepare(root,ev)
    ips11.package(root,ev,PINS,with_ui=True)
    import repair11
    repair11.collect(root,ev)


def virtual(b):
    import build
    path=b.base/'xorg-server-21.1.25'
    build.port.xorg(b,path)
    b.env['CPPFLAGS']+=' -I/usr/include/pixman-1 -I/usr/include/X11/dri -I'+str(b.include/'drm')
    b.env['CFLAGS']+=' -D_REENTRANT -DXTHREADS -DXUSE_MTSAFE_API'
    xkm=b.prefix/'var/xkb'
    xkm.mkdir(mode=0o700,parents=True)
    b.run(path,'autoreconf','--install','--force')
    b.run(path,'./configure','--prefix='+str(b.prefix),'--libdir='+str(b.lib),
          '--disable-install-setuid','--disable-systemd-logind','--disable-xephyr',
          '--disable-xnest','--enable-xvfb','--disable-kdrive','--disable-xorg',
          '--disable-config-udev','--disable-config-hal','--disable-glamor','--disable-glx',
          '--disable-dri','--disable-dri2','--disable-dri3','--without-dtrace',
          '--with-xkb-path='+str(b.base/'xkeyboard-config-2.44'),
          '--with-xkb-bin-directory='+str(b.prefix/'bin'),'--with-xkb-output='+str(xkm),
          '--with-default-xkb-rules=evdev','--with-default-xkb-model=pc105',
          '--with-default-xkb-layout=us,ru','--with-default-xkb-options=grp:alt_shift_toggle')
    b.run(path,'gmake','-j3','V=1')
    exe=path/'hw/vfb/Xvfb'
    if (exe.parent/'.libs/Xvfb').is_file():exe=exe.parent/'.libs/Xvfb'
    require(exe.read_bytes()[:6]==b'\x7fELF\x02\x01','Xvfb')
    shutil.copyfile(exe,b.prefix/'bin/Xvfb')
    b.run(b.base,'ldd',exe)
    flags=sp.check_output(['pkg-config','--cflags','--libs','gtk+-3.0'],env=b.env,text=True)
    b.run(b.base,'gcc','-m64',HERE/'tray11.c',*shlex.split(flags),'-lX11','-o',b.prefix/'bin/tray11')
    b.run(b.base,'gcc','-m64','-D__EXTENSIONS__',HERE/'window11.c','-lX11','-lXtst','-o',b.prefix/'bin/window11')


def resolve(names):
    result={}
    for k,row in PROBES.items():
        missing={}
        found={}
        for name in row['other_required']:
            matches=[lib for lib in LIBS if name in names[lib]]
            if matches:found[name]=matches
            else:missing[name]=True
        result[k]=dict(system_symbols=found,absent=sorted(missing),xorg=len(row['xorg_exports']),
                       primary=row['required'],weak=row['weak'],runtime='NOT TESTED')
        require(len(found)+len(missing)+result[k]['xorg']==row['required'],'symbol partition')
    return result


def exports(ev,write=False):
    names={}
    for lib in LIBS:
        path=ev/('ddx-'+lib+'.txt')
        if write:path.write_bytes(sp.check_output(['/usr/gnu/bin/nm','-D','--defined-only','/lib/64/'+lib]))
        names[lib]={l.split()[-1].split('@')[0] for l in path.read_text().splitlines() if len(l.split())>=3}
        require(names[lib],'empty exports')
    return resolve(names)


def resources(usr,private):
    """Absolute resource keys cannot rely on XDG_DATA_DIRS. Work on copies only."""
    schemas=usr/'share/glib-2.0/schemas'
    layout=usr/'share/mate-panel/layouts/offline.layout'
    layout.write_text(LAYOUT)
    override=schemas/'99_offline.gschema.override'
    override.write_text("[org.mate.panel]\ndefault-layout='"+str(layout)+
        "'\n[org.mate.Marco.general]\ntheme='Raleigh'\ncompositing-manager=false\n")
    sp.run(['glib-compile-schemas',schemas],check=True)
    for f in (schemas/'gschemas.compiled',layout,override):f.chmod(0o644)
    require(desktop11.notification(usr)=='private Exec','notification service')
    for key in ['caja','mate-panel','themes']:
        shutil.copytree(usr/'share'/key,private/key)
    # Restrict path rewriting to this VM-only resource directory in .rodata.
    trace={}
    for rel in ['themes/Raleigh/metacity-1/metacity-theme-1.xml','caja/caja.css','caja/caja-desktop.css',
                'caja/ui/caja-shell-ui.xml','mate-panel/layouts/offline.layout']:
        require(sha(private/rel)==sha(usr/'share'/rel),'copied resource '+rel)
    for name in ('caja','mate-panel'):
        path=usr/'bin'/name
        raw=bytearray(path.read_bytes())
        old=b'/usr/share/'+name.encode()
        new=bytes(private)+b'/'+name.encode()
        require(len(old)==len(new) and raw[:6]==b'\x7fELF\x02\x01','profile path')
        offset,=struct.unpack_from('<Q',raw,40)
        size,n,index=struct.unpack_from('<HHH',raw,58)
        require(size==64 and index<n and offset+n*size<=len(raw),'ELF sections')
        strings,=struct.unpack_from('<Q',raw,offset+index*size+24)
        changes=[]
        for i in range(n):
            key,kind,flags,addr,a,length=struct.unpack_from('<IIQQQQ',raw,offset+i*size)
            if raw[strings+key:strings+key+8]!=b'.rodata\0':continue
            require(kind==1 and not flags&5 and a+length<=len(raw),'read-only data')
            for m in re.finditer(old,memoryview(raw)[a:a+length]):
                start=a+m.start()
                raw[start:start+len(old)]=new
                changes.append(start)
        trace[name]=dict(before=sha(path),positions=changes)
        path.write_bytes(raw)
        trace[name]['after']=sha(path)
    return trace


def process_log(text):
    def jsonline(label):
        lines=[l[len(label):] for l in text.splitlines() if l.startswith(label)]
        return json.loads(lines[0]) if len(lines)==1 else None
    services=jsonline('BUS ') or []
    panel=jsonline('PANEL ') or []
    stable=(isinstance(panel,list) and len(panel)==2 and isinstance(panel[0],str)
            and panel[0].startswith(':') and panel[0]==panel[1])
    exit_info=jsonline('EXIT ') or {}
    required={'org.mate.Panel','org.mate.Caja','org.gnome.SessionManager'}
    ok=required<=set(services)
    lines=text.splitlines()
    def once(value):return lines.count(value)==1
    wm=once('EWMH wm=1 managed=1 focus=1 resized=1 exposed=1 tray=1 errors=0')
    keys=once('INPUT shift caps groups PASS') and once('POINTER pressed=1 released=1')
    tray=once('MOCK XEmbed manager=external requests=0 embedded=1 activation=1 popup=1')
    warnings=[x for x in ('Cant find the layout file','Could not find a theme','Unable to load ui file',
              "Can't parse Caja","already one running",'CRITICAL','Failed to unregister client') if x in text]
    ended=(set(exit_info)=={'session','window','tray','logout','caja','before','services'}
           and isinstance(exit_info['services'],list)
           and all(type(exit_info[k]) is int for k in ('session','window','tray','logout'))
           and exit_info.get('session')==exit_info.get('window')==exit_info.get('tray')==exit_info.get('logout')==0
           and exit_info.get('caja') in (0,'managed') and exit_info.get('before') is None
           and not required.intersection(exit_info.get('services',required)))
    return dict(services=services,window=wm,real_tray=tray,exit=exit_info,
                same_panel=stable,input=keys,
                bindings='BINDINGS 0' in lines and any(l.startswith('GI GTK 3 ') for l in lines),problems=warnings,
                desktop=bool(ok and wm and stable and keys and tray and ended and not warnings))


def session(b,usr,uid,creds,index,backend=None):
    import session10 as s
    ev=b.evidence
    name='desk-'+str(index)
    home=b.base/name
    auth=home/'.Xauthority'
    for d in [home,*[home/k for k in ('etc','config','cache','state','run','tmp','.themes')]]:
        d.mkdir(mode=0o700)
        os.chown(d,uid,creds['group'])
    shutil.copytree(usr/'share/themes/Raleigh',home/'.themes/Raleigh')
    auth.write_bytes(s.cookie())
    auth.chmod(0o600)
    os.chown(auth,uid,creds['group'])
    base=ips11.desktop_env(b.base)
    base.update(PATH=str(b.prefix/'bin')+':'+str(usr/'libexec/mate')+':'+base['PATH'],
        XAUTHORITY=str(auth),HOME=str(home),XDG_RUNTIME_DIR=str(home/'run'),
        XDG_CONFIG_HOME=str(home/'config'),XDG_CONFIG_DIRS=str(home/'etc'),
        XDG_CACHE_HOME=str(home/'cache'),XDG_STATE_HOME=str(home/'state'),
        DBUS_SYSTEM_BUS_ADDRESS='unix:path='+str(home/'no-system-bus'),TMPDIR=str(home/'tmp'),
        XDG_CURRENT_DESKTOP='MATE',DESKTOP_SESSION='mate',GSETTINGS_BACKEND='memory',GDK_BACKEND='x11',
        NO_AT_BRIDGE='1',GSETTINGS_SCHEMA_DIR=str(usr/'share/glib-2.0/schemas'),
        MATE_PANEL_APPLETS_DIR=str(usr/'share/mate-panel/applets'),
        LIBGL_ALWAYS_SOFTWARE='1',GALLIUM_DRIVER='softpipe')
    import bindings11
    bindings11.environment(base,usr)
    if backend:backend.environment(b,base)
    result={'uid':uid,'programs':{},'cleanup':'NOT TESTED'}
    def check_socket():
        require(not any(os.path.lexists(f) for f in s.SOCKETS),'display in use')
    check_socket()
    for app in desktop11.APPS:
        actual=Path(shutil.which(app,path=base['PATH']))
        require(actual in (usr/'bin'/app,b.prefix/'bin'/app),'desktop path')
        result.setdefault('executed',{})[app]=dict(path=str(actual),sha256=sha(actual))
        r=sp.run(['ldd','-r',actual],env=base,cwd=home,capture_output=True,timeout=30,**creds)
        result['programs'][app]=dict(rc=r.returncode,out=(r.stdout+r.stderr).decode(errors='replace'))
    desktop11.readiness(result['programs'])
    log=ev/(name+'.log')
    ready=ev/(name+'.ready')
    with ready.open('xb') as fd,(ev/(name+'-server.log')).open('wb') as err,log.open('wb') as f:
        args=list(map(str,[b.prefix/'bin/Xvfb',':910','-displayfd',fd.fileno(),'-screen','0','1024x768x24',
            '-auth',auth,'-nolisten','tcp','-noreset','-fp','built-ins']))
        if backend:args=backend.arguments(home,fd.fileno())
        result['args']=args
        server=sp.Popen(args,cwd=home,env=backend.server_env(base) if backend else base,stdout=err,stderr=sp.STDOUT,stdin=sp.DEVNULL,
                        pass_fds=(fd.fileno(),),start_new_session=True,**creds)
        try:
            s.until(server,ready,b'910\n')
            require(ready.read_bytes()==b'910\n','display number')
            result['server']=server.pid
            for tool in ('pcred','pfiles','pldd'):
                out=sp.check_output(['/usr/bin/'+tool,str(server.pid)],timeout=15,env=base)
                (ev/(name+'-'+tool+'.log')).write_bytes(out)
            if backend:backend.observe(b,name,result,base,creds)
            cmd=['dbus-run-session','--','/usr/bin/python3','-Bu',usr/'bin/mate_control11.py']
            with sp.Popen(cmd,env=dict(base,DISPLAY=':910'),cwd=home,stdin=sp.DEVNULL,
                          stdout=f,stderr=sp.STDOUT,start_new_session=True,**creds) as proc:
                try:
                    result['rc']=proc.wait(timeout=90)
                finally:
                    try:
                        time.sleep(2)
                        result['group_before_cleanup']=desktop11.members(proc.pid)
                        if result['group_before_cleanup']:
                            os.killpg(proc.pid,signal.SIGTERM)
                            time.sleep(2)
                            if desktop11.members(proc.pid):os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    if proc.poll() is None:proc.kill()
                    proc.wait()
                    result['remaining']=desktop11.members(proc.pid)
                    result['cleanup']='FAIL' if result['remaining'] else 'PASS'
            require(server.poll() is None,'server exited early')
        finally:
            result['server_rc']=s.stop(server)
            auth.unlink(missing_ok=True)
            if backend and (home/'Xorg.log').is_file():shutil.copyfile(home/'Xorg.log',ev/(name+'-Xorg.log'))
    check_socket()
    result['evidence']=process_log(log.read_text(errors='replace'))
    return result


def check_payloads(root,files):
    require(files,'empty IPS input')
    for key,meta in files.items():require(sha(root/key)==meta['sha256'],key)


def guest(ev,backend=None):
    import pwd
    require(sys.platform.startswith('sunos') and os.getuid()==0 and Path.cwd()==ROOT.parent,'wrong VM')
    sys.path[:0]=[str(GPU/k) for k in ('run008','run009','run010')]
    import build
    os.environ.setdefault('LD_LIBRARY_PATH_64','/usr/gcc/14/lib/amd64')
    ledger=read(ev/'ips-transfer.json')
    require(ledger['manifests']==PINS and not ledger['errors'],'desktop input set')
    check_payloads(ROOT,ledger['files'])
    print('IPS verified',len(ledger['files']),'files on',sys.version.split()[0],flush=True)
    report={'symbols':exports(ev,True),'runs':[]}
    (ev/'ddx11-symbols.json').write_text(json.dumps(report['symbols'],indent=2)+'\n')
    build.inputs.verify_recipes(ROOT,repo='portx')
    if backend:b=backend.build_server(ev,report)
    else:
        b=build.Suite(ROOT,ev)
        b.execute('B',steps=['ninja','macros',*build.X_DEPS])
        require(all(v['status']=='PASS' for v in b.rows.values()),'Xvfb prerequisites')
        with (ev/'xvfb-build.log').open('w') as b.log:
            b.record=dict(commands=[])
            virtual(b)
    usr=ROOT/'mate/usr'
    import repair11,bindings11
    bindings11.setup(b)
    report['repair']=repair11.setup(b,usr)
    keys=ROOT/'xkeyboard-config-2.44'
    for f in [*usr.parent.rglob('*'),usr.parent,b.prefix,*b.prefix.rglob('*'),keys,*keys.rglob('*')]:
        if not f.is_symlink():f.chmod(0o755 if f.is_dir() or f.parent.name in ('bin','mate') else 0o644)
    shutil.copyfile(HERE/'mate_control11.py',usr/'bin/mate_control11.py')
    (usr/'bin/mate_control11.py').chmod(0o644)
    shutil.copyfile(HERE/'gtk_mock11.py',usr/'bin/gtk_mock11.py')
    (usr/'bin/gtk_mock11.py').chmod(0o644)
    if backend:backend.controller(usr)
    import session10
    for parent in {p.parent for p in session10.SOCKETS[1:]}|{Path('/tmp/.ICE-unix')}:
        if not os.path.lexists(parent):
            parent.mkdir(mode=0o700)
            parent.chmod(0o1777)
        require(parent.is_dir() and not parent.is_symlink() and parent.stat().st_uid==0,'display directory')
    u=pwd.getpwnam('nobody')
    require(u.pw_uid>0,'unprivileged')
    state=b.prefix/'var/xkb'
    os.chown(state,u.pw_uid,u.pw_gid)
    state.chmod(0o700)
    modes={f:stat.S_IMODE(f.stat().st_mode) for f in [ROOT,ROOT.parent]}
    private=Path('/tmp/mt911')
    private.mkdir(mode=0o755)
    try:
        private.chmod(0o755)
        report['assets']=resources(usr,private)
        if 'caja_binary' in report['repair']:
            report['menus']=repair11.use_source_ui(ROOT,usr,ev)
        for f in modes:f.chmod(0o711)
        for i in [1,2]:
            report['runs'].append(session(b,usr,u.pw_uid,dict(user=u.pw_uid,group=u.pw_gid,extra_groups=[]),i,backend))
            (ev/'desktop11.json').write_text(json.dumps(report,indent=2)+'\n')
        if backend:backend.after(b,u,report)
    finally:
        for f,mode in modes.items():f.chmod(mode)
        shutil.rmtree(private)


def validate(ev,backend=None):
    sys.path[:0]=[str(GPU/k) for k in ('run009','run010')]
    import server10,xinputs11
    if backend:backend.verify_inputs(ev)
    else:xinputs11.verify(ev)
    import full10
    require(read(ev/'r10-rules.json')==full10.RULES,'N02 keyboard rule bytes')
    r=read(ev/'desktop11.json')
    require((ev/'packages-before.txt').read_bytes()==(ev/'packages-after.txt').read_bytes()!=b'','packages')
    ledger=read(ev/'ips-transfer.json')
    require(not ledger['errors'] and ledger['manifests']==PINS and
            all(sha(ev/'manifests11'/(k+'.p5m'))==v['sha256'] for k,v in PINS.items()),'FMRI')
    require('IPS verified '+str(len(ledger['files']))+' files on ' in (ev/'guest.log').read_text(),'IPS in guest')
    for key in ('caja','mate-panel'):
        change=r['assets'][key]
        require(change['before']==ledger['files']['mate/usr/bin/'+key]['sha256'] and
                bool(change['positions'])==(change['before']!=change['after']),'resource trace')
    require(exports(ev)==r['symbols'] and not any(v['absent'] for v in r['symbols'].values()),'DDX system')
    require(len(r['runs'])==2 and len({v['server'] for v in r['runs']})==2,'desktop restarts')
    repair=read(ev/'request.json')['stage']!='R11-P08'
    if repair:
        import repair11
        repair11.verify(ev)
        require(r['repair']==read(ev/'repair11.json') and
                r['repair']['source_blob']==repair11.ORIGINAL,'source trial')
    extra=read(ev/'request.json')['stage'] not in ('R11-P08','R11-P09')
    if extra:
        import bindings11
        bindings11.verify(ev)
        links=read(ev/'private-links.json')
        require(links['libnotify']==dict(chain=['libnotify.so','libnotify.so.4','libnotify.so.4.0.0'],
                sha256=ledger['files']['mate/usr/lib/amd64/libnotify.so.4.0.0']['sha256']),'libnotify alias')
    paired=read(ev/'request.json')['stage'] not in ('R11-P08','R11-P09','R11-P10')
    if paired and 'caja_binary' in r['repair']:
        require(repair11.verify_ui(r['menus'],ledger),'Caja menu actions')
    verdict=[]
    for i,rec in enumerate(r['runs'],1):
        name='desk-'+str(i)
        def log(k):return (ev/(name+k)).read_text(errors='replace')
        args=rec['args']
        if backend:
            require(args==backend.arguments(ROOT/name,int(args[3])) and log('.ready')=='910\n','private Xorg')
        else:
            require(args[:3]==[str(ROOT/'prefix/bin/Xvfb'),':910','-displayfd'] and
                    args[4:]==['-screen','0','1024x768x24','-auth',str(ROOT/name/'.Xauthority'),
                        '-nolisten','tcp','-noreset','-fp','built-ins'] and log('.ready')=='910\n','server')
        server10.credentials(log('-pcred.log'),rec['server'],rec['uid'])
        server10.local_descriptors(log('-pfiles.log'))
        desktop11.readiness(rec['programs'])
        require(rec['uid']>0 and rec['cleanup']=='PASS' and not rec['remaining'] and rec['server_rc']==0
                and 'PRIVATE UID '+str(rec['uid']) in log('.log'),'unprivileged lifecycle')
        parsed=process_log(log('.log'))
        require(parsed==rec['evidence'],'observation')
        passed=parsed['desktop'] and rec['rc']==0 and not rec['group_before_cleanup']
        if repair:
            for app in ('caja','marco'):
                key=app+'_binary'
                actual=rec['executed'][app]
                if key in r['repair']:
                    require(actual==dict(path=str(ROOT/'prefix/bin'/app),sha256=r['repair'][key]),'trial path')
                else:
                    require(actual['path']==str(ROOT/'mate/usr/bin'/app) and app+'_error' in r['repair'],'fallback')
                    passed=False
            passed=passed and all(s not in log('.log') for s in ('assertion \'loop != NULL', 'Failed to load theme'))
            passed=passed and 'CAJA quit=0 exited=0 removed=True' in log('.log').splitlines()
        if extra:
            lines=log('.log').splitlines()
            parsed=dict(parsed,private_gi=('PRIVATE GTK3 XEmbed activation=1 popup=1 PASS' in lines
                    and 'PRIVATE BINDINGS 0' in lines),svg_loader=bool(links['svg']),
                    svg_warning='Could not load a pixbuf' in log('.log'))
        if paired:
            passed=passed and 'missing action' not in log('.log') and 'menus' in r
        verdict.append(dict(result='PASS' if passed else 'BLOCKED',**parsed))
    return dict(desktop=verdict,symbols=r['symbols'],hardware='NOT TESTED',display='private Xorg' if backend else 'Xvfb only')


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='collect':collect(*map(Path,sys.argv[2:]))
    elif mode=='guest':guest(Path(sys.argv[2]))
    elif mode=='inspect':
        summary=validate(Path('evidence'))
        Path('outputs').mkdir(exist_ok=True)
        Path('outputs/inventory.json').write_text(json.dumps(summary,indent=2)+'\n')
        print(summary)
    else:raise ValueError(mode)
