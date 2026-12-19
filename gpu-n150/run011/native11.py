"""Build the target DDXs separately. No copy of virtual.conf or VM server."""
from pathlib import Path
import json,os,shutil,re,sys,tarfile,traceback
import profiles11 as p,hid11,paths11
from profiles11 import c,require,relocate,module9
from inputs11 import MOUSE,KEYS
from ips11 import sha
NATIVE_SOURCE='chuwi-xorg'
SERVER='xorg-server-21.1.25'
TARGET=p.TARGET
STAGE=c.ROOT/'target11'
DDX={'mouse_drv.so':MOUSE,'kbd_drv.so':KEYS}


def source(path):
    if path.startswith(p.XKB):return 'xkeyboard-config-2.44'
    n=Path(path).name
    if n in DDX:return DDX[n]
    if path in c.MODULES or path==p.DATA:return SERVER
    if n.startswith('libva'):return 'libva'
    if n.startswith('libigdgmm'):return 'gmm'
    if n.startswith('iHD'):return 'media'
    if n.startswith('libdrm'):return 'libdrm-2.4.134'
    for k,v in zip(c.AUX+['xkbcomp'],('spirv_tools','libfontenc','libXfont2','libxkbfile',
                                     'libxcvt','xcb-util-errors','xkbcomp')):
        if k==n:return c.build.inputs.DEPS[v]['root']
    return 'mesa-26.2.7'


def capture(b,src,args):
    # The source contains only the base illumos port and autoreconf at this point.
    # VM defaults and first-client trace patches are applied AFTER this fork.
    shutil.copytree(src,b.base/NATIVE_SOURCE,symlinks=True)
    b.target_environment=b.env.copy()
    b.target_opts=args


def server(b,r):
    src=b.base/NATIVE_SOURCE
    b.env=b.target_environment.copy()
    opts=[a for a in b.target_opts if not a.startswith(('--prefix=','--libdir=','--with-dri-driver-path=',
                                 '--with-xkb-output=','--with-xkb-bin-directory='))]
    opts+=['--prefix='+str(TARGET),'--libdir='+str(TARGET/'lib'),
           '--with-xkb-path='+str(TARGET/'share/X11/xkb'),'--with-xkb-bin-directory='+str(TARGET/'bin'),
           '--with-xkb-output='+str(TARGET/'var/xkb'),'--with-module-dir='+str(TARGET/'lib/xorg/modules'),
           '--with-serverconfig-path='+str(TARGET/'lib/xorg'),'--without-dtrace',
           '--enable-config-hal','--with-default-xkb-rules=base','--with-default-xkb-layout=us,ru',
           '--with-default-xkb-model=pc105','--with-default-xkb-options=grp:alt_shift_toggle']
    pc=b.pc/'dri.pc'
    saved=pc.read_bytes()
    try:
        edit,count=re.subn('^dridriverdir=.+$','dridriverdir='+str(TARGET/'lib/dri'),saved.decode(),flags=re.M)
        require(count==1,'dri.pc')
        pc.write_text(edit)
        b.run(src,*opts)
    finally:
        pc.write_bytes(saved)
    r['configure']=list(map(str,opts))
    config='\n'.join(f.read_text() for f in (src/'include').glob('*config.h'))
    (b.evidence/'native-config.txt').write_text(config)
    for k,v in p.CONFIG.items():
        paths={s.rstrip('/') for s in re.findall('^#define '+k+' "([^"]+)"$',config,re.M)}
        require(paths=={str(TARGET/v)},str((k,paths)))
        r['defaults'][k]=paths.pop()
    r['features']={k:bool(re.search('^#define '+k+' 1$',config,re.M)) for k in
                   ('PRESENT','GLAMOR','GLAMOR_HAS_GBM','GLXEXT','DRI3','CONFIG_HAL')}
    b.run(src,'gmake','-j3','V=1')
    sdk=b.base/'target-headers'
    b.run(src,'gmake','install-data','DESTDIR='+str(sdk))
    headers=sdk/TARGET.relative_to('/')/'include/xorg'
    require((headers/'xorg-server.h').is_file(),'server headers')
    # The SDK in DESTDIR supplies the headers, not those from /usr.
    r['hid_build_input']=hid11.copy(headers)
    pcdir=b.base/'ddx11-pc'
    pcdir.mkdir()
    (pcdir/'xorg-server.pc').write_text(f"""sdkdir={headers}
moduledir={TARGET}/lib/xorg/modules
Name: xorg-server
Description: private 21.1.25 DDX SDK
Version: 21.1.25
Cflags: -I{headers} -I{b.include} -I/usr/include/pixman-1
""")
    b.env['PKG_CONFIG_PATH']=str(pcdir)+':'+b.env['PKG_CONFIG_PATH']
    require(b.capture('pkg-config','--variable=sdkdir','xorg-server').strip()==str(headers),'foreign SDK')
    result={name:src/'hw/xfree86'/rel for name,rel in c.MODULES.items()}
    for name,key in DDX.items():
        root=b.base/key
        try:
            b.run(root,'./configure','--prefix='+str(TARGET),'--libdir='+str(TARGET/'lib'),
                  '--with-xorg-module-dir='+str(TARGET/'lib/xorg/modules'))
            b.run(root/'src','gmake','-j2','V=1')
            raw=root/'src/.libs'/name
            require(raw.is_file(),'input DDX')
            sym=b.capture('/usr/gnu/bin/nm','-D','--defined-only',raw)
            require(name.split('_')[0]+'ModuleData' in sym,'module entry')
            if name=='mouse_drv.so':
                text=(root/'src/sun_mouse.c').read_text()
                require('VUID' in text and 'sun_mouse' in (root/'src/Makefile').read_text(),'VUID')
                r['vuid_source']=sha(text.encode())
            else:
                depfiles=list((root/'src/.deps').glob('*sun_kbd*'))
                require(any(hid11.HID in f.read_text(errors='replace') for f in depfiles),'sun_kbd dependency')
                r['kbd_deps']=[line.strip() for f in depfiles for line in f.read_text(errors='replace').splitlines() if hid11.HID in line]
            result[p.INPUT+name]=raw
        except Exception as exc:
            traceback.print_exc(file=b.log)
            r['blocked'][name]=str(exc)
    return result


def notices(b,name):
    folder=b.base/name
    out=b.evidence/'licenses11'/name
    out.mkdir(exist_ok=True,parents=True)
    for file in sorted(folder.iterdir()):
        if file.is_file() and not file.is_symlink() and file.name.lower().startswith(
                ('copying','license','notice','copyright','licence','patents')):
            shutil.copyfile(file,out/file.name)
    for file in (folder/'docs/license.rst',folder/'docs/license.html'):
        if file.is_file():shutil.copyfile(file,out/file.name)
    for sub in ('LICENSES','licenses'):
        parent=folder/sub
        if parent.is_dir():
            for n in parent.iterdir():
                if n.is_file() and not n.is_symlink():shutil.copyfile(n,out/n.name)
    if not any(out.iterdir()):
        # Some projects carry the licence only in source headers.
        chunks=set()
        for f in folder.rglob('*.[ch]'):
            if not f.is_file() or f.is_symlink():continue
            with f.open('rb') as stream:
                text=stream.read(16000)
            m=re.match(rb'\s*(/\*.*?\*/)',text,re.S)
            if m and b'opyright' in m[1]:chunks.add(m[1])
        if chunks:(out/'source-notices.txt').write_bytes(b'\n'.join(sorted(chunks))+b'\n')
    return {f.name:sha(f.read_bytes()) for f in sorted(out.iterdir())}


def build(b):
    ev=b.evidence
    r=dict(files={},objects={},env=p.environment(TARGET),moved=str(STAGE),abi={},load={},
           defaults={},limit=p.LIMIT,blocked={},licenses={},build_hidden=False)
    initial=b.env.copy()
    try:
        sources=server(b,r)
        temp=b.base/'stage11'
        r['path_edits']={}
        for n in list(p.NATIVE)+sorted(set(sources)-set(c.MODULES)):
            dest=temp/n
            dest.parent.mkdir(parents=True,exist_ok=True)
            if n in sources:
                shutil.copyfile(sources[n],dest)
                b.run(b.base,'/usr/bin/elfedit','-e','dyn:runpath '+relocate.runpath(n),dest)
            else:
                shutil.copyfile(relocate.MOVED/n,dest)
            r['path_edits'][n]=paths11.apply(dest)
            dest.chmod(0o755 if n.startswith('bin/') else 0o644)
        # Runtime data only, no rules generation scripts or test fixtures.
        x=b.base/'xkeyboard-config-2.44'
        for part in ('compat','geometry','keycodes','symbols','types','rules'):
            for f in (x/part).rglob('*'):
                if not f.is_file() or f.is_symlink() or f.name.startswith('.') or f.suffix in (
                        '.build','.py','.sh','.in','.part','.am','.po','.pot','.bak'):continue
                if part=='rules' and f.name not in ('base','evdev','base.xml','evdev.xml','base.lst','evdev.lst'):continue
                dest=temp/p.XKB/f.relative_to(x)
                dest.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(f,dest)
        shutil.copyfile(b.base/SERVER/'dix/protocol.txt',temp/p.DATA)
        temp.rename(STAGE)
        for f in sorted(STAGE.rglob('*')):
            if not f.is_file():continue
            n=str(f.relative_to(STAGE))
            mod=source(n)
            if mod not in r['licenses']:r['licenses'][mod]=notices(b,mod)
            blob=f.read_bytes()
            r['files'][n]=dict(sha256=sha(blob),bytes=len(blob),component=mod,
                               arch='amd64' if blob.startswith(b'\x7fELF') else 'data')
            if n.startswith('lib/xorg/modules/'):
                r['abi'][f.name]=module9.record(f.name,blob,p.DDX.get(f.name))
        # Capture even if later inspection fails. Only redistributable project
        # objects with a source licence may enter the user-space artifact.
        require(all(r['licenses'].values()),'missing notices '+str([k for k,v in r['licenses'].items() if not v]))
        p.policy(r['files'],r['env'],r['defaults'],r['abi'])
        hidden=b.base/'hidden-target11'
        hidevm=b.base/'hidden-vm11'
        b.prefix.rename(hidden)
        try:
            relocate.MOVED.rename(hidevm)
            try:
                require(not any(os.path.lexists(n) for n in (b.prefix,relocate.MOVED,temp,TARGET)),'old path')
                r['build_hidden']=True
                b.env=p.environment(STAGE)
                for n,entry in r['files'].items():
                    if entry['arch']!='amd64':continue
                    f=STAGE/n
                    row=r['objects'][n]=dict(elf=b.capture('elfdump','-e',f),
                        dynamic=b.capture('elfdump','-d',f),ldd=b.capture('ldd',f,allow=True))
                    entry['dynamic']=p.dependencies(n,row,STAGE)
                for key,order in relocate.ORDERS.items():
                    args=[item for n in order if n!='joint9.so' for item in (STAGE/'lib'/n,','.join(c.API[n]))]
                    r['load'][key]=b.capture(b.base/'loader9',*args,allow=True)
                b.run(b.base,STAGE/'bin/xkbcomp','-w','0','-xkm',c.HERE/'map9.xkb',b.base/'native.xkm')
                r['xkm']=sha((b.base/'native.xkm').read_bytes())
                import full10
                r['full_xkb']=full10.series(STAGE/'bin/xkbcomp',STAGE/p.XKB,ev,'native',b.env)
            finally: hidevm.rename(relocate.MOVED)
        finally: hidden.rename(b.prefix)
        r['resolved']=p.validate(r)
        # Only the staged file list. No links, test binaries, installed files, or KMOD.
        arc=b.base/'chuwi11.tar.xz'
        with tarfile.open(arc,'w:xz',preset=4) as t:
            for n in r['files']:
                t.add(STAGE/n,arcname=n,recursive=False)
        r['archive']=sha(arc.read_bytes())
        outputs=ev.parent/'outputs'
        outputs.mkdir(exist_ok=True)
        shutil.copyfile(arc,outputs/arc.name)
        (outputs/'HOLD.txt').write_text(p.LIMIT+'\nOFFLINE ONLY. No installation.\n',encoding='utf-8')
    finally:
        b.env=initial
        (ev/'native11.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
