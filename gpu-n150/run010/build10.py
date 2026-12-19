"""Fresh private build of the unified profile and an isolated Xorg session."""
from pathlib import Path
import json, os, platform, shutil, sys, traceback
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run009'))
import build9, contract as c, relocate, module9
from relocate import MOVED
from contract import require
import full10, mesa10, inputs10, server10

PATHS={'XKB_BASE_DIRECTORY':'share/X11/xkb','XKB_BIN_DIRECTORY':'bin',
       'XKM_OUTPUT_DIR':'var/xkb','DEFAULT_MODULE_PATH':'lib/xorg/modules',
       'DRI_DRIVER_PATH':'lib/dri'}
VIRTUAL={
 'drivers/dummy_drv.so':('xf86-video-dummy-0.4.1','VIDEODRV','X.Org Video Driver',[0,4,1]),
 'input/void_drv.so':('xf86-input-void-1.4.2','XINPUT','X.Org XInput driver',[1,4,2])}


def runtime_pc(text):
    # Xorg 21.1.25 configure.ac asks pkg-config, not --with-dri-driver-path.
    import re
    lines=re.findall(r'^dridriverdir=.+$',text,re.M)
    require(len(lines)==1,'dri.pc variable')
    return text.replace(lines[0],'dridriverdir='+str(MOVED/PATHS['DRI_DRIVER_PATH']))


def paths(config):
    import re
    result={}
    for key,path in PATHS.items():
        values={v.rstrip('/') for lines in config.values() for line in lines
                for v in re.findall('^#define '+key+' "([^"]+)"$',line)}
        require(values=={str(MOVED/path)},'private '+key+' '+str(values))
        result[key]=values.pop()
    return result


class Session(build9.Unified):
    stages=('R10-X01','R10-X02','R10-X03',)
    runtime_dri=MOVED/'lib/dri'

    def patches(self,src,*args):
        super().patches(src,*args)
        if src.name=='mesa-26.2.7':
            with (self.evidence/'r10-mesa.diff').open('w') as stream:
                proof=mesa10.apply(src,stream,c.build.port.edit)
                self.record['mesa10']=proof
                require(proof==json.loads((c.GPU/'evidence/run010/mesa10.json').read_text()),'Mesa edits')

    def meson(self,src,*args):
        if src.name=='mesa-26.2.7':
            require(args[0]=='-Dgallium-drivers=iris','Mesa recipe')
            args=('-Dgallium-drivers=iris,softpipe',*args[1:])
        return super().meson(src,*args)

    def run(self,cwd,*args):
        if cwd==self.base/'xorg-server-21.1.25' and args[0]=='./configure':
            with (self.evidence/'r10-server.diff').open('w') as stream:
                server10.apply(cwd,stream,c.build.port.edit)
            args=tuple(a for a in args if not a.startswith(('--with-dri-driver-path=',
                       '--with-xkb-output=','--with-xkb-bin-directory=')))
            args+=tuple('--with-'+k+'='+str(MOVED/PATHS[v]) for k,v in zip(
                 ['xkb-path','xkb-bin-directory','xkb-output','module-dir'],PATHS))
            args+=('--with-default-xkb-rules=evdev','--with-default-xkb-layout=us,ru',
                   '--with-default-xkb-model=pc105','--with-default-xkb-options=grp:alt_shift_toggle',
                   '--disable-config-udev','--disable-config-hal','--without-dtrace',
                   '--with-serverconfig-path='+str(MOVED/'lib/xorg'))
            pc=self.pc/'dri.pc'
            require(pc.is_file() and not pc.is_symlink(),'private dri.pc')
            saved=pc.read_bytes()
            require(self.capture('pkg-config','--variable=dridriverdir','dri').strip()==str(self.lib/'dri'),
                    'build DRI')
            try:
                pc.write_text(runtime_pc(saved.decode()))
                require(self.capture('pkg-config','--variable=dridriverdir','dri').strip()==str(self.runtime_dri),
                        'runtime DRI')
                return super().run(cwd,*args)
            finally:
                pc.write_bytes(saved)
        return super().run(cwd,*args)

    def server9(self):
        super().server9()
        self.record['defaults']=paths(self.record['config'])
        self.record['full10']=full10.series(self.prefix/'bin/xkbcomp',
            self.base/inputs10.XKB,self.evidence,'full',self.env)

    def tools10(self):
        src=self.base/'xorg-server-21.1.25'
        sdk=self.base/'sdk10'
        self.run(src,'gmake','install-data','DESTDIR='+str(sdk))
        include=sdk/self.prefix.relative_to('/')/'include/xorg'
        require((include/'xorg-server.h').is_file(),'private DDX headers')
        headers=['-I'+str(p) for p in (include,self.include,self.include/'drm',Path('/usr/include/pixman-1'))]
        common=['gcc','-m64','-std=gnu11','-D__EXTENSIONS__','-D_POSIX_PTHREAD_SEMANTICS',
                '-D_REENTRANT','-DXTHREADS','-DXUSE_MTSAFE_API',*headers]
        result={}
        for rel,(folder,kind,label,v) in VIRTUAL.items():
            dest=MOVED/'lib/xorg/modules'/rel
            dest.parent.mkdir(exist_ok=True,parents=True)
            tree=self.base/folder/'src'
            files=sorted(tree.glob('*.c'))
            require(len(files)==(1 if kind=='XINPUT' else 2),'driver inputs')
            for f in files:
                print('DDX source',f,full10.sha(f),file=self.log)
            self.run(tree,*common,'-include','xorg-server.h','-shared','-fPIC',
                     *['-DPACKAGE_VERSION_'+k+'='+str(n) for k,n in zip(('MAJOR','MINOR','PATCHLEVEL'),v)],
                     *files,'-Wl,-h,'+dest.name,'-o',dest)
            self.run(tree,'/usr/gnu/bin/nm','-D','--defined-only',dest)
            result[rel]=module9.record(dest.name,dest.read_bytes(),(kind,label,v))
        self.run(self.base,*common,'-Wall','-Werror',HERE/'client10.c','-Wl,-z,defs',
                 '-Wl,-R'+relocate.runpath('bin/client10'),self.lib/'libGL.so.1',
                 '-lXtst','-lX11','-o',MOVED/'bin/client10')
        return result

    def session(self):
        import session10
        runtime=self.base/'relocated9'
        require(MOVED==runtime,'root')
        # Both Mesa names are installed symlinks to the very same libdril.
        require((self.lib/'dri/swrast_dri.so').samefile(self.lib/'dri/iris_dri.so'),'libdril aliases')
        shutil.copyfile(self.runtime_dri/'iris_dri.so',self.runtime_dri/'swrast_dri.so')
        xkb=runtime/PATHS['XKB_BASE_DIRECTORY']
        shutil.copytree(self.base/inputs10.XKB,xkb)
        modules=self.tools10()
        protocol=self.base/'xorg-server-21.1.25/dix/protocol.txt'
        require(full10.sha(protocol)==server10.PROTOCOL,'server protocol')
        shutil.copyfile(protocol,runtime/'lib/xorg/protocol.txt')
        hidden=self.base/'offline9'
        self.prefix.rename(hidden)
        try:
            require(not os.path.lexists(self.prefix) and not (self.base/'pack9').exists(),'old tree')
            session10.run(self,modules)
        finally:
            hidden.rename(self.prefix)


if __name__=='__main__':
    base,ev=map(Path,sys.argv[1:3])
    if platform.system()!='SunOS' or base!=c.ROOT or sys.argv[3:]!=['SESSION']:
        sys.exit('disposable OpenIndiana guest only')
    os.environ.setdefault('LD_LIBRARY_PATH_64','/usr/gcc/14/lib/amd64')
    c.build.inputs.verify_recipes(base)
    b=Session(base,ev)
    b.execute('UNIFIED',steps=c.STEPS)
    if all(b.rows[k]['status']=='PASS' for k in ['xorg','server9','mesa','relocate']):
        b.record=dict(commands=[])
        with (ev/'r10-session.log').open('w') as b.log:
            try: b.session()
            except Exception:
                traceback.print_exc(file=b.log)
                print('Session failed. Preserve guest logs.',flush=True)
