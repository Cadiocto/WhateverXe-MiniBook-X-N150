"""Disposable Xorg seat. No access to input devices, system X servers or HAL."""
import io,json,traceback,os,re,shutil,shlex,sys,tarfile,subprocess as sp
from pathlib import Path
HERE=Path(__file__).resolve().parent
GPU=HERE.parent
OLD=GPU/'run011'
sys.path[:0]=[str(GPU/k) for k in ('run011','run010','run009','run008')]
import desk_trial11 as d, inputs11, xinputs11, inputs10, input11, client11, handoff11
from git11 import sha,read,require
from desk_trial11 import ROOT
P=ROOT/'prefix'
SERVER='xorg-server-21.1.25'
XMOD='lib/xorg/modules'
DDX={name:(inputs11.DDX+name+ext,digest) for name,(ext,digest) in inputs11.TARS.items()}
DDX.update({name:(inputs10.URL+sub+name+'.tar.xz',digest) for name,(sub,digest)
            in inputs10.PINS.items() if name!=inputs10.XKB})


def collect(root,ev):
    d.collect(root,ev)
    if read(ev/'request.json')['stage'].startswith('R12-J'):
        import joint12
        joint12.collect(root,ev)
    logs={}
    try:
        for name,(url,digest) in DDX.items():
            raw=xinputs11.acquire(url,digest,logs.setdefault(name,[]))
            with tarfile.open(fileobj=io.BytesIO(raw)) as t:
                for m in t:
                    require(Path(m.name).parts[:1]==(name,),'unsafe DDX root')
                    t.extract(m,root,filter='data')
    finally:
        (ev/'drivers12.json').write_text(json.dumps(logs,indent=2)+'\n')
    verify_inputs(ev)


def verify_inputs(ev):
    xinputs11.verify(ev)
    log=read(ev/'drivers12.json')
    require(log.keys()==DDX.keys(),'drivers')
    for key,(url,digest) in DDX.items():
        require(log[key][-1]==dict(url=xinputs11.locations(url)[len(log[key])-1],sha256=digest),key)


def minimal(b):
    import build,server10
    path=b.base/SERVER
    build.port.xorg(b,path)
    b.env['CPPFLAGS']+=' -I/usr/include/pixman-1 -I/usr/include/X11/dri -I/usr/include/libdrm'
    b.env['CFLAGS']+=' -D_REENTRANT -DXTHREADS -DXUSE_MTSAFE_API'
    xkm=P/'var/xkb'
    xkm.mkdir(mode=0o700,parents=True)
    b.run(path,'autoreconf','--install','--force')
    with (b.evidence/'server12.diff').open('w') as stream:
        server10.apply(path,stream,build.port.edit)
    b.run(path,'./configure','--prefix='+str(P),'--libdir='+str(b.lib),
          '--disable-install-setuid','--disable-systemd-logind','--disable-xephyr',
          '--disable-xnest','--disable-xvfb','--disable-kdrive','--enable-xorg',
          '--disable-config-udev','--disable-config-hal','--disable-glamor','--disable-glx',
          '--disable-dri','--disable-dri2','--disable-dri3','--without-dtrace',
          '--enable-present','--disable-modesetting','--disable-static',
          '--with-module-dir='+str(P/XMOD),'--with-serverconfig-path='+str(P/'lib/xorg'),
          '--with-xkb-path='+str(P/'share/X11/xkb'),
          '--with-xkb-bin-directory='+str(P/'bin'),'--with-xkb-output='+str(xkm),
          '--with-default-xkb-rules=evdev','--with-default-xkb-model=pc105',
          '--with-default-xkb-layout=us,ru','--with-default-xkb-options=grp:alt_shift_toggle')
    b.run(path,'gmake','-j3','V=1')
    exe=path/'hw/xfree86/Xorg'
    require(exe.read_bytes()[:6]==b'\x7fELF\x02\x01','Xorg')
    shutil.copyfile(exe,P/'bin/Xorg')
    b.run(path,'ldd','-r',exe)


def drivers(b,report):
    import build10 as x, native11 as n, hid11, profiles11 as q, module9
    path=ROOT/SERVER
    sdk=ROOT/'sdk12'
    b.run(path,'gmake','install-data','DESTDIR='+str(sdk))
    include=sdk/P.relative_to('/')/'include/xorg'
    require((include/'xorg-server.h').is_file(),'private headers')
    report['hid']=hid11.copy(include)
    headers=['-I'+str(p) for p in (include,b.include,b.include/'drm',Path('/usr/include/pixman-1'))]
    common=['gcc','-m64','-std=gnu11','-D__EXTENSIONS__','-D_POSIX_PTHREAD_SEMANTICS',
            '-D_REENTRANT','-DXTHREADS','-DXUSE_MTSAFE_API',*headers]
    modules=report['modules']={}
    def record(dest,spec):
        row=module9.record(dest.name,dest.read_bytes(),spec)
        require(row['current']==12101025 and row['version']==spec[2] and
                row['abi']==x.c.ABI[spec[0]],dest.name)
        modules[str(dest)]=row
        for flag,tag in (('--defined-only','exports'),('--undefined-only','imports')):
            (b.evidence/(dest.name+'-'+tag)).write_text(b.capture('/usr/gnu/bin/nm','-D',flag,dest))
    for rel,(folder,kind,label,v) in x.VIRTUAL.items():
        dest=P/XMOD/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        tree=ROOT/folder/'src'
        files=sorted(tree.glob('*.c'))
        require(len(files)==(1 if kind=='XINPUT' else 2),'driver inputs')
        b.run(tree,*common,'-include','xorg-server.h','-shared','-fPIC',
              *['-DPACKAGE_VERSION_'+k+'='+str(a) for k,a in zip(('MAJOR','MINOR','PATCHLEVEL'),v)],
              *files,'-Wl,-h,'+dest.name,'-o',dest)
        record(dest,(kind,label,v))
    pcdir=ROOT/'ddx12-pc'
    pcdir.mkdir()
    (pcdir/'xorg-server.pc').write_text(f"""sdkdir={include}
moduledir={P}/{XMOD}
Name: xorg-server
Description: private 21.1.25 DDX SDK
Version: 21.1.25
Cflags: -I{include} -I{b.include} -I/usr/include/pixman-1
""")
    b.env['PKG_CONFIG_PATH']=str(pcdir)+':'+b.env['PKG_CONFIG_PATH']
    require(b.capture('pkg-config','--variable=sdkdir','xorg-server').strip()==str(include),'foreign SDK')
    source=ROOT/inputs11.MOUSE/'src/sun_mouse.c'
    require(sha(source)==input11.SUN,'mouse source')
    b.run(source.parent,'git','apply','--no-index',OLD/'vuid-edges.diff')
    report['patched']=sha(source)
    # Both the DDX and FIFO variant must look up errno on Xorg's
    # input thread. A process-global errno drops the pending VUID batch.
    b.env['CFLAGS']+=' -D_REENTRANT'
    for name,key in n.DDX.items():
        root=ROOT/key
        b.run(root,'./configure','--prefix='+str(P),'--libdir='+str(b.lib),
              '--with-xorg-module-dir='+str(P/XMOD))
        b.run(root/'src','gmake','-j2','V=1')
        dest=P/XMOD/'input'/name
        shutil.copyfile(root/'src/.libs'/name,dest)
        record(dest,q.DDX[name])
        if name=='mouse_drv.so':
            require(b'PreserveButtonEdges' in dest.read_bytes(),'missing option')
        else:
            require(any(hid11.HID in f.read_text(errors='replace') for f in
                        (root/'src/.deps').glob('*sun_kbd*')),'sun_kbd dependency')
        n.notices(b,key)
    (b.evidence/'server-exports').write_text(b.capture('/usr/gnu/bin/nm','-D','--defined-only',P/'bin/Xorg'))


def probes(b):
    flags=b.capture('pkg-config','--cflags','--libs','gtk+-3.0')
    b.run(ROOT,'gcc','-m64',OLD/'tray11.c',*shlex.split(flags),'-lX11','-o',P/'bin/tray11')
    b.run(ROOT,'gcc','-m64','-D__EXTENSIONS__',OLD/'window11.c','-lX11','-lXtst','-o',P/'bin/window11')
    pre=(GPU/'run010/client10.c').read_text().split('#include <GL/')[0]
    h=(OLD/'probe11.h').read_text().split('static const unsigned int palette11')[0]
    # Keep the presentation test independent of the window manager's decoration/focus.
    init="""    XSetWindowAttributes a={0};
    a.override_redirect=True;
    XChangeWindowAttributes(d,test,CWOverrideRedirect,&a);
    XMapRaised(d,test);
    XResizeWindow(d,test,64,48);
    XSync(d,False);
"""
    h=h[:h.index('    XSelectInput')]+init+h[h.index('    xcb_connection_t'):]
    (ROOT/'present12.c').write_text(pre+"""
#define REQUIRE(c) do {if (!(c)) {fprintf(stderr,"failed %d %s\\n",__LINE__,#c);exit(1);}} while(0)
static Display *d;
"""+h+"""
int main(void) {
    d=XOpenDisplay(NULL); REQUIRE(d);
    present11(DefaultRootWindow(d));
    XCloseDisplay(d);
    return 0;
}
""")
    b.run(ROOT,'gcc','-m64',ROOT/'present12.c','-lxcb-present','-lxcb','-lX11','-o',P/'bin/present12')


def link_test(b):
    # Compare GNU-style and native Solaris map segment flags, including exit status.
    import struct
    test=ROOT/'relro12.c'
    test.write_text('extern int puts(const char *); int (*const p)(const char *)=puts; int main(void){return p("VM");}\n')
    results=[]
    for i,opts in enumerate([[],['-Wl,-z,now'],['-Wl,-z,now,-z,relro']]):
        out=ROOT/('relro12-'+str(i))
        row=b.capture('gcc','-m64',test,'-o',out,*opts,allow=True)
        row['args']=opts
        if row['rc']==0:
            row['sha256']=sha(out)
            row['elfdump']=b.capture('elfdump','-p','-d',out)
            raw=out.read_bytes()
            offset,=struct.unpack_from('<Q',raw,32)
            stride,count=struct.unpack_from('<HH',raw,54)
            row['types']=[struct.unpack_from('<I',raw,offset+stride*j)[0] for j in range(count)]
            row['gnu_relro']=0x6474e552 in row['types']
        results.append(row)
    (b.evidence/'link12.json').write_text(json.dumps(results,indent=2)+'\n')


def build_server(ev,report):
    import build,build9,server10
    class Trial(build9.Unified):
        stages=('R12-D01',)
    gl=read(ev/'request.json')['stage'].startswith('R12-J')
    if gl:
        import joint12
        b=joint12.stack(ev)
    else:
        b=Trial(ROOT,ev)
        b.execute('B',steps=['ninja','macros',*build.X_DEPS])
    require(all(v['status']=='PASS' for v in b.rows.values()),'Xorg prerequisites')
    env=b.env.copy()
    with (ev/'xorg12-build.log').open('w') as b.log:
        b.record=dict(commands=[])
        link_test(b)
        if gl:joint12.tools(b,report)
        else:minimal(b)
        drivers(b,report)
        require(report['patched']=='ab5bbf5afd52c8c0cd7ec413f3464d8ccffa1a7ed87900e6a05fe5a17e0ad39a','candidate')
        for path in ('mouse_drv.so','kbd_drv.so'):
            shutil.copyfile(P/XMOD/'input'/path,ev/path)
        import seat12
        try:
            report['fixture']=dict(abi=seat12.build(b))
        except Exception as exc:
            traceback.print_exc(file=b.log)
            report['fixture']=dict(error=str(exc))
        probes(b)
    b.env=env
    require(sha(ROOT/SERVER/'dix/protocol.txt')==server10.PROTOCOL,'protocol')
    shutil.copyfile(ROOT/SERVER/'dix/protocol.txt',P/'lib/xorg/protocol.txt')
    shutil.copytree(ROOT/inputs10.XKB,P/'share/X11/xkb')
    (P/'conf.d').mkdir()
    (P/'conf.d/10-private.conf').write_text('# VM only\n')
    conf=(GPU/'run010/virtual.conf').read_text()
    if gl:conf=conf.replace('    Load "glx"','    Load "mouse"\n    Load "kbd"\n    Load "glx"')
    else:conf=conf.replace('    Load "glx"\n    Load "glamoregl"','    Load "mouse"\n    Load "kbd"\n    Disable "glx"')
    (P/'virtual.conf').write_text(conf)
    (ev/'virtual12.conf').write_text(conf)
    (P/'fixture.conf').write_text(seat12.configure(conf))
    shutil.copyfile(P/'fixture.conf',ev/'fixture12.conf')
    compiler=P/'bin/xkbcomp'
    compiler.rename(P/'bin/xkbcomp.real')
    compiler.write_text((OLD/'xkm11.sh').read_text().replace('relocated9','prefix').replace('$root/home','$HOME'))
    report['server']=sha(P/'bin/Xorg')
    (ev/'built12.json').write_text(json.dumps(report,indent=2)+'\n')
    return b


def arguments(home,fd):
    return list(map(str,[P/'bin/Xorg',':910','-displayfd',fd,'-auth',home/'.Xauthority',
        '-nolisten','tcp','-seat','run012','-noreset','-config',P/'virtual.conf','-configdir',P/'conf.d',
        '-logfile',home/'Xorg.log','-logverbose','6','-verbose','4','-fp','built-ins','-modulepath',P/XMOD]))


def controller(usr):
    p=usr/'bin/mate_control11.py'
    text=p.read_text()
    mark="        window=sp.run(['window11'],timeout=12)"
    require(text.count(mark)==1,'MATE probe')
    p.write_text(text.replace(mark,mark+"""
        print('PRESENT_RC',sp.run(['present12'],timeout=20).returncode,flush=True)
        for line in sp.check_output(['/usr/bin/ps','-e','-o','pid,pgid,comm'],text=True).splitlines():
            words=line.split()
            if len(words)==3 and words[1]==str(os.getpgrp()) and os.path.basename(words[2]) in (
                    'mate-session','mate-panel','caja','marco'):
                sp.run(['/usr/bin/pldd',words[0]],timeout=10)
"""))


def environment(b,env):
    if 'mesa' in b.rows:
        env.update(LIBGL_DRIVERS_PATH=str(b.lib/'dri'),GBM_BACKENDS_PATH=str(b.lib/'gbm'))
    env['LD_LIBRARY_PATH_64']=str(b.lib)+':'+env['LD_LIBRARY_PATH_64']


def server_env(base):
    return dict(base,LD_BIND_NOW='1')


def observe(b,name,result,base,creds):
    import server10
    home=Path(base['HOME'])
    server10.keyboard((home/'generated.xkm').read_bytes())
    for key in ('compiler.log','generated.xkm'):
        shutil.copyfile(home/key,b.evidence/(name+'-'+key))
    pldd=(b.evidence/(name+'-pldd.log')).read_text().splitlines()
    result['bindings']={str(p):sha(p) for p in map(Path,[P/'bin/Xorg',*pldd[1:]]) if p.is_absolute() and p.is_file()}
    result['bind_now']=True
    if 'mesa' in b.rows:
        import joint12
        joint12.glx(b,name,result,base,creds)


def after(b,u,report):
    import seat12
    trial=report['fixture']
    if 'error' not in trial:
        try:seat12.run(b,u,trial)
        except Exception as exc:
            traceback.print_exc()
            trial['error']=str(exc)
    (b.evidence/'fixture12.json').write_text(json.dumps(trial,indent=2)+'\n')
    paths=set()
    for i in [1,2]:
        lines=(b.evidence/f'desk-{i}.log').read_text(errors='replace').splitlines()
        paths.update(x for x in lines if x.startswith('/') and Path(x).is_file())
    (b.evidence/'desktop-libs.json').write_text(json.dumps({x:sha(Path(x)) for x in sorted(paths)},indent=2)+'\n')


def validate(ev):
    import server10
    v=d.validate(ev,sys.modules[__name__])
    r=read(ev/'desktop11.json')
    for i,(trial,rec) in enumerate(zip(v['desktop'],r['runs']),1):
        txt=(ev/f'desk-{i}.log').read_text(errors='replace')
        pl=(ev/f'desk-{i}-pldd.log').read_text().splitlines()
        require(pl[0].startswith(str(rec['server'])+':') and str(P/'bin/Xorg') in pl[0] and
                rec['bindings'][str(P/'bin/Xorg')]==r['server'] and rec['bind_now'],'Xorg PID or hash')
        if 'gl' not in r:require(not any(re.search(r'/dri/|libG[LBl]|libEGL|libgallium',v) for v in pl),'unexpected GL')
        server10.keyboard((ev/f'desk-{i}-generated.xkm').read_bytes())
        trial['loaded']={k:rec['bindings'].get(k)==record['sha256'] for k,record in r['modules'].items()}
        if trial['result']=='PASS':
            handoff11.controls(txt)
            handoff11.bindings(txt,trial)
        from jointgate12 import present_fields
        status=[line for line in txt.splitlines() if line.startswith('PRESENT_RC ')]
        trial['present']=client11.events(txt) if status==['PRESENT_RC 0'] and present_fields(txt) else 'FAIL'
    v['ddx']='PASS' if all(all(t['loaded'].values()) for t in v['desktop']) else 'FAIL'
    if 'fixture' in r:
        import seat12
        v['xi2']=seat12.check(ev)
        for k in ('mouse_drv.so','kbd_drv.so'):
            require(sha(ev/k)==r['modules'][str(P/XMOD/'input'/k)]['sha256'],'module file')
    if 'gl' in r:
        import joint12
        v['mesa']=joint12.validate(ev,r)
    else:v['mesa']='EXCLUDED'
    return v


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='collect':collect(*map(Path,sys.argv[2:]))
    elif mode=='guest':d.guest(Path(sys.argv[2]),sys.modules[__name__])
    elif mode=='inspect':
        summary=validate(Path('evidence'))
        Path('outputs').mkdir(exist_ok=True)
        Path('outputs/inventory.json').write_text(json.dumps(summary,indent=2)+'\n')
        print(summary)
    else:raise ValueError(mode)
