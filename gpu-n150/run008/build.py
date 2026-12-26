"""Private, source-only userland qualification. No GPU clients are started."""
from pathlib import Path
import contextlib
import hashlib
import json
import os
import platform
import re
import shlex
import subprocess as sp
import sys
import traceback
import inputs
import port
from focus_build import Focus

PC = ('LLVMSPIRVLib','libclc','SPIRV-Tools','fontutil','xtrans','xkbfile','xfont2',
      'libxcvt','xcb-errors','xorg-macros','pciaccess','fontenc','gbm','egl','gl',
      'libdrm','libva','igdgmm','libva-x11','epoxy','xproto','xkbcomp')
X_DEPS = ('font-util','xtrans','libxkbfile','libfontenc','libXfont2','libxcvt',
          'xcb-util-errors','xkbcomp')
A_DEPS = ('translator','clc','spirv_tools')
LLVM = Path('/usr/clang/21')
HERE = Path(__file__).resolve().parent


def plan(scope):
    if scope=='AB':
        return ['inventory','libdrm','ninja',*A_DEPS,'mesa','macros',*X_DEPS,'xorg','desktop','final']
    return (['inventory','libdrm','ninja']+
            (['libva','va_x11','gmmlib','uapi','media'] if 'C' in scope else [])+
            (['macros',*X_DEPS,'xorg'] if 'B' in scope else [])+
            ([*A_DEPS,'mesa'] if 'A' in scope else [])+['final'])


class Suite(Focus):
    def __init__(self, base, ev):
        super().__init__(base,ev)
        self.paths = [self.pc,self.prefix/'share/pkgconfig',LLVM/'lib/pkgconfig',
                      LLVM/'share/pkgconfig',Path('/usr/lib/amd64/pkgconfig'),Path('/usr/share/pkgconfig')]
        search = ':'.join(map(str,self.paths))
        runtime = str(self.lib)+':/usr/gcc/14/lib/amd64:/usr/clang/21/lib'
        self.env.update(PKG_CONFIG_PATH=search,PKG_CONFIG_LIBDIR=search,
            LD_LIBRARY_PATH_64=runtime,ACLOCAL_PATH=str(self.prefix/'share/aclocal'),
            PATH=str(self.prefix/'bin')+':'+self.env['PATH']+':/usr/clang/21/bin',
            LDFLAGS='-m64 -L'+str(self.lib)+' -Wl,-R'+runtime,
            CPPFLAGS='-I'+str(self.include),PYTHONDONTWRITEBYTECODE='1')

    def run(self,cwd,*args):
        if args[:2]==('ninja','-j2') and cwd.name=='mesa-26.2.7-build':
            # Ask for several independent compiler diagnostics. The original
            # non-zero Ninja exit is mandatory even after one failed target.
            args=('ninja','-j3','-k','8')
        if args[0] not in ('ninja','gmake') and args[:2]!=('cmake','--build'):
            return super().run(cwd,*args)
        line=list(map(str,args))
        self.record['commands'].append(line)
        self.log.write('\n'+str(cwd)+' $ '+repr(line)+'\n')
        self.log.flush()
        import signal
        with sp.Popen(line,cwd=cwd,env=self.env,stdout=self.log,stderr=sp.STDOUT,
                      start_new_session=True) as proc:
            try:
                code=proc.wait(timeout=4200)
            except sp.TimeoutExpired:
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                raise
            if code:
                raise sp.CalledProcessError(code,line)

    def src(self,key):
        path = self.base/inputs.DEPS[key]['root']
        if not path.is_dir():
            raise FileNotFoundError(key+' missing source')
        return path

    def inventory(self):
        for pkg in PC:
            proc = sp.run(['pkg-config','--modversion',pkg],env=self.env,text=True,
                          stdout=sp.PIPE,stderr=sp.STDOUT)
            self.record.setdefault('pkg',{})[pkg] = proc.stdout.strip() if not proc.returncode else None
            print(pkg,proc.returncode,proc.stdout.strip(),file=self.log)
        for directory in (LLVM,Path('/usr/lib/amd64'),Path('/usr/share/pkgconfig')):
            for pattern in ('*spirv*','*SPIRV*','*libclc*','*fontutil*','*xtrans*','*xfont2*','*xkbfile*','*xcvt*','*xcb-errors*'):
                for path in directory.rglob(pattern):
                    print('file',path,file=self.log)
        self.run(self.base,'llvm-config','--version','--cmakedir','--libdir')
        self.run(self.base,'gcc','-dumpfullversion')

    final = inventory

    def cmake(self,name,*extra):
        opts = ['-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',*extra]
        dest = self.base/(name+'-build')
        generator=(['-G','Ninja'] if name=='media' else
                   ['-G','Unix Makefiles','-DCMAKE_MAKE_PROGRAM=/usr/bin/gmake'])
        self.run(self.base,'cmake','-S',name,'-B',dest,*generator,
                 '-DCMAKE_POLICY_VERSION_MINIMUM=3.5',
                 '-DCMAKE_INSTALL_PREFIX='+str(self.prefix),'-DCMAKE_INSTALL_LIBDIR=lib',
                 '-DCMAKE_BUILD_TYPE=Release','-DFETCHCONTENT_FULLY_DISCONNECTED=ON',*opts)
        db = json.loads((dest/'compile_commands.json').read_text())
        self.record['entries'] = len(db)
        if name=='media':
            flags = {f for c in db for f in shlex.split(c['command']) if
                     re.fullmatch(r'-D(?:__linux__|__linux|LINUX|linux)(?:=.*)?',f)}
            if flags:
                raise ValueError('unsupported definitions '+repr(flags))
            print('checked media commands',len(db),file=self.log)
        if name=='media':
            if any('/xe/' in c['file'] or '/cmrtlib/' in c['file'] or
                   '-DENABLE_XE_KMD' in c['command'] for c in db):
                raise ValueError('unexpected Linux Xe KMD or CMRT source')
            import decode
            from pathlib import PurePath
            expected=set(decode.UNITS)|{'decode_'+c+'_pipeline_'+('g12' if c=='av1' else 'm12')
                                      for c,_,_ in decode.CODECS.values()}
            units=[row for row in db if PurePath(row['file']).stem in expected]
            (self.evidence/'media-adln.json').write_text(json.dumps(units,indent=2)+'\n')
            import va_port
            import media_s09
            selection=va_port.selection(db,media_s09.TARGETS)
            self.record['focus']=selection
            listing=sp.check_output(['ninja','-t','targets','all'],cwd=dest,
                                    env=self.env,text=True)
            (self.evidence/'media-ninja-targets.txt').write_text(listing)
            targets=va_port.graph_targets(dest,selection,listing)
            self.record['focus_targets']=targets
            self.run(dest,'ninja','-j2','-k','0',*targets)
            self.record['focus_pass']=True
            link=sp.check_output(["ninja","-t","commands"],cwd=dest,env=self.env,text=True)
            links=[line for line in link.splitlines() if "iHD_drv_video.so" in line and " -o " in line]
            (self.evidence/"media-link.txt").write_text("\n".join(links)+"\n")
            import media_s10
            if len(links)!=1 or any('-D_VC1_DECODE_SUPPORTED' in c['command'] for c in db):
                raise ValueError('expected one link and disabled VC1')
            self.record['vc1_delta']=media_s10.verify_plan(listing,links[0])
            self.run(dest,'ninja','-j3','-k','24')
        else:
            self.run(dest,'cmake','--build','.', '--parallel','2')
        if name=='gmm':
            link = next(dest.rglob('igfx_gmmumd_dll.dir/link.txt')).read_text()
            (self.evidence/'gmm-link.txt').write_text(link)
            (self.evidence/'gmm-compile.json').write_text(json.dumps(db,indent=2)+'\n')
            names = [Path(c['file']).name for c in db]
            expected = json.loads((HERE.parent/'evidence/run007/gmm-linux.json').read_text())['units']
            wanted = {Path(p).name for p in expected}
            linked = {Path(v).name[:-2] for v in shlex.split(link) if v.endswith('.o')}
            self.record.update(linked=sorted(linked),units=sorted(names))
            if len(wanted)!=42 or wanted!=linked or wanted!=set(names) or len(names)!=42:
                raise ValueError('unconfirmed GMM inputs '+repr((wanted-linked,wanted-set(names))))
        return dest

    def va_x11(self):
        super().va_x11()
        self.run(self.base/'va-x-build','meson','install','--no-rebuild')
        self.run(self.base,'pkg-config','--modversion','libva-x11','libva-glx')

    def uapi(self):
        import pat
        private=self.base/'probe-include'
        private.mkdir()
        merged=pat.compose((self.include/'drm/i915_drm.h').read_bytes(),
                           (self.base/'media'/pat.REL).read_bytes())
        (private/'i915_drm.h').write_bytes(merged)
        self.record['private_header']=pat.sha(merged)
        self.run(self.base,'g++','-std=c++17','-Wall','-Werror','-m64','-D__EXTENSIONS__',
                 '-I'+str(private),'-I'+str(self.include/'drm'),'-c',HERE/'interface.cpp','-o',self.base/'interface.o')
        self.run(self.base,'/usr/gnu/bin/nm','-u',self.base/'interface.o')
        import media_abi
        symbols=['/usr/gnu/bin/nm','-C','--defined-only',self.base/'interface.o']
        self.run(self.base,*symbols)
        self.record['getparam']=media_abi.getparam(
            sp.check_output(symbols,text=True,env=self.env))

    def prepare_media_capabilities(self):
        return False

    def media(self):
        # Unified's capabilities probe requires the original Intel source.
        after_cap9 = self.prepare_media_capabilities()
        with (self.evidence/'media-edits.diff').open('w') as log:
            import fences06
            self.record['media_sync'] = fences06.media(self.base/'media', log, port.edit,
                                                       after_cap9=after_cap9)
            import va06
            self.record['media_va06'] = va06.apply(self.base/'media', log, port.edit,
                                                 after_cap9=after_cap9)
            port.media(self.base/'media',self.include,log)
        import pat
        header=pat.sha((self.base/'media'/pat.REL).read_bytes())
        if self.rows['uapi'].get('private_header')!=header:
            raise ValueError('different probe and driver UAPI')
        self.record['private_header']=header
        self.run(self.base,'pkg-config','--modversion','igdgmm','libdrm','libva','libva-x11')
        # 24.4.4 offers cmrtlib separately. It has its own Linux-only discovery.
        self.record['cmrtlib']='SEPARATE FAIL R8-S02'
        obj=self.base/'oi_bdf.o'
        drm=self.lib/'libdrm.so.2'
        self.run(self.base,'gcc','-fPIC','-fvisibility=hidden','-std=gnu11','-m64','-Wall','-Werror',
                 '-D__EXTENSIONS__','-D_POSIX_PTHREAD_SEMANTICS','-I'+str(self.include),
                 '-I'+str(self.include/'drm'),'-c',HERE/'oi_bdf.c','-o',obj)
        self.run(self.base,'/usr/gnu/bin/nm','-u',obj)
        self.run(self.base,'gcc','-shared','-m64','-Wl,-z,defs',obj,drm,'-o',self.base/'bdf-link.so')
        self.run(self.base,'elfdump','-d',self.base/'bdf-link.so')
        self.cmake('media','-DOI_BDF_OBJECT='+str(obj),'-DOI_DRM_LIBRARY='+str(drm),
                   '-DENABLE_NONFREE_KERNELS=OFF','-DBUILD_KERNELS=OFF',
                   '-DBUILD_CMRTLIB=OFF','-DENABLE_XE_KMD=OFF')
        driver = next((self.base/'media-build').rglob('iHD_drv_video.so'),None)
        if not driver:
            raise ValueError('iHD output missing')
        self.run(self.base,'elfdump','-d',driver)
        exported=sp.check_output(['/usr/gnu/bin/nm','-D','--defined-only',driver],text=True)
        self.run(self.base,'/usr/gnu/bin/nm','-D','--undefined-only',driver)
        self.run(self.base,'/usr/gnu/bin/nm','-D','--defined-only',driver)
        self.run(self.base,'elfdump','-e',driver)
        if driver.read_bytes()[:6]!=b'\x7fELF\x02\x01':
            raise ValueError('not ELF64 LE')
        if '__vaDriverInit_' not in exported:
            raise ValueError('missing VA driver entry')
        self.record['iHD']=hashlib.sha256(driver.read_bytes()).hexdigest()

    def auto(self,src,*opts):
        self.run(src,'./configure','--prefix='+str(self.prefix),'--libdir='+str(self.lib),*opts)
        self.run(src,'gmake','-j2')
        self.run(src,'gmake','install')

    def macros(self):
        self.auto(self.base/'util-macros-1.20.2')
        self.run(self.base,'pkg-config','--exact-version=1.20.2','xorg-macros')

    def xdep(self,key):
        src=self.src(key)
        if key in ('libxcvt','libxkbfile'):
            dest=self.meson(src)
            self.run(dest,'meson','install','--no-rebuild')
        else:
            if key=='xtrans':
                for p in sorted((self.base/'portx/components/x11/xtrans/patches').glob('*.patch')):
                    port.exact(self,src,p,1)
            flags = ['--enable-builtins','--with-bzip2'] if key=='libXfont2' else []
            self.auto(src,*flags)

    def xorg(self):
        src=self.base/'xorg-server-21.1.25'
        port.xorg(self,src)
        self.env['CPPFLAGS']+=' -I/usr/include/pixman-1 -I/usr/include/X11/dri -I'+str(self.include/'drm')
        self.env['CFLAGS']+=' -D_REENTRANT -DXTHREADS -DXUSE_MTSAFE_API'
        self.run(self.base,'pkg-config','--modversion','xkbfile','epoxy','xtrans',
                 'xfont2','xcb-errors','libxcvt','gbm','egl','gl','libdrm')
        xkm=self.prefix/'var/xkb'
        xkm.mkdir(mode=0o700,parents=True)
        self.run(src,'autoreconf','--install','--force')
        extra=[]
        if 'mesa' in self.rows and self.rows['mesa']['status']=='PASS':
            self.run(self.base,'pkg-config','--variable=dridriverdir','dri')
            if '--with-dri-driver-path' in (src/'configure').read_text():
                extra.append('--with-dri-driver-path='+str(self.lib/'dri'))
        self.run(src,'./configure','--prefix='+str(self.prefix),'--libdir='+str(self.lib),*extra,
                 '--disable-install-setuid','--disable-systemd-logind','--disable-xephyr',
                 '--disable-xnest','--disable-xvfb','--disable-kdrive','--enable-xorg',
                 '--with-xkb-output='+str(xkm),'--with-xkb-bin-directory='+str(self.prefix/'bin'),
                 '--enable-glamor','--enable-glx','--enable-dri3',
                 '--enable-present','--enable-dri2','--enable-dri','--disable-static')
        config=(src/'include/dix-config.h').read_text()
        (self.evidence/'xorg-dix-config.h.txt').write_text(config)
        for flag in ('DRI3','PRESENT','GLAMOR','GLAMOR_HAS_GBM','GLXEXT'):
            if '#define '+flag+' 1' not in config.splitlines():
                raise ValueError('server extension missing '+flag)
        self.run(src,'gmake','-j2')
        self.verify_files(src,('Xorg','modesetting_drv.so','libglamoregl.so'))

    def tool(self,key,*opts):
        src = self.src(key)
        dest = self.base/(key+'-build')
        self.run(self.base,'cmake','-S',src,'-B',dest,'-G','Ninja',
                 '-DCMAKE_BUILD_TYPE=Release','-DCMAKE_INSTALL_PREFIX='+str(self.prefix),
                 '-DCMAKE_INSTALL_LIBDIR=lib','-DCMAKE_POLICY_VERSION_MINIMUM=3.5',
                 '-DCMAKE_INSTALL_RPATH='+str(self.lib)+';/usr/clang/21/lib;/usr/gcc/14/lib/amd64',
                 '-DFETCHCONTENT_FULLY_DISCONNECTED=ON',*opts)
        self.run(dest,'ninja','-j2' if key=='translator' else '-j3')
        self.run(dest,'cmake','--install','.')

    def translator(self):
        self.tool('translator','-DBUILD_SHARED_LIBS=ON','-DLLVM_DIR=/usr/clang/21/lib/cmake/llvm',
                  '-DLLVM_SPIRV_INCLUDE_TESTS=OFF',
                  '-DLLVM_EXTERNAL_SPIRV_HEADERS_SOURCE_DIR='+str(self.src('translator_headers')))
        self.run(self.base,'pkg-config','--modversion','LLVMSPIRVLib')

    def clc(self):
        self.tool('clc','-DLLVM_CMAKE_DIR=/usr/clang/21/lib/cmake/llvm',
                  '-DLLVM_SPIRV='+str(self.prefix/'bin/llvm-spirv'),
                  '-DLIBCLC_TARGETS_TO_BUILD=spirv-mesa3d-;spirv64-mesa3d-')
        self.run(self.base,'pkg-config','--modversion','libclc')

    def spirv_tools(self):
        self.tool('spirv_headers')
        self.tool('spirv_tools','-DBUILD_SHARED_LIBS=ON','-DSPIRV_TOOLS_BUILD_STATIC=OFF',
                  '-DSPIRV_SKIP_TESTS=ON','-DSPIRV_SKIP_EXECUTABLES=ON',
                  '-DSPIRV-Headers_SOURCE_DIR='+str(self.src('spirv_headers')))
        self.run(self.base,'pkg-config','--modversion','SPIRV-Tools')

    def verify_files(self,root,names):
        for name in names:
            paths=[p for p in root.rglob(name) if p.is_file() and p.read_bytes()[:6]==b'\x7fELF\x02\x01']
            if not paths:
                raise ValueError('no ELF64 '+name)
            self.run(root,'elfdump','-d',paths[0])
            if name in ('modesetting_drv.so','libglamoregl.so'):
                self.run(root,'/usr/gnu/bin/nm','-D','--defined-only',paths[0])
            self.record.setdefault('elf',{})[name]=hashlib.sha256(paths[0].read_bytes()).hexdigest()

    def patches(self,src,folder,count,level):
        if folder=='portmesa/components/x11/mesa/patches':
            import fences06
            self.record['iris_sync'] = fences06.iris(src, self.log, port.edit)
            self.record['private_bo'] = fences06.private_bo(src, self.log, port.edit)
            self.record['external_bo'] = fences06.external_bo(src, self.log, port.edit)
            port.mesa(self,src)
        else:
            super().patches(src,folder,count,level)

    def mesa(self):
        self.env['CFLAGS']+=' -D_XOPEN_SOURCE=700 -fstack-protector-all'
        self.env['CPPFLAGS']+=' -D__STDC_CONSTANT_MACROS -D__STDC_LIMIT_MACROS -Drestrict=__restrict__ -DHAVE_NOATEXIT'
        self.env['LDFLAGS']+=' -Wl,-znolazyload -Wl,-z,rescan-now'
        super().mesa()
        dest=self.base/'mesa-26.2.7-build'
        self.run(dest,'meson','install','--no-rebuild')
        self.verify_files(self.prefix,('iris_dri.so','libEGL.so.1','libGL.so.1','libgbm.so.1'))

    def desktop(self):
        import desktop
        if any(self.rows[key]['status']!='PASS' for key in ('libdrm','mesa','xorg')):
            raise ValueError('incomplete desktop')
        server=desktop.server(self.evidence)
        expected=self.lib/'dri'
        if server['drivers']!=str(getattr(self,'runtime_dri',expected)) or not (expected/'iris_dri.so').is_file():
            raise ValueError('DRI directory mismatch')
        for component in ('gbm','gl','egl'):
            self.run(self.base,'pkg-config','--exact-version=26.2.7',component)
            self.run(self.base,'pkg-config','--variable=pcfiledir',component)
            directory=sp.check_output(['pkg-config','--variable=pcfiledir',component],
                                      text=True,env=self.env).strip()
            if Path(directory)!=self.pc:
                raise ValueError('non-private '+component)
        libraries=['libGL.so.1','libEGL.so.1','libgbm.so.1','libdrm.so.2']
        target=self.base/'desktop-link.so'
        self.run(self.base,'gcc','-fPIC','-shared','-std=gnu11','-m64','-Werror',
                 '-D__EXTENSIONS__','-D_POSIX_PTHREAD_SEMANTICS','-I'+str(self.include),
                 '-I'+str(self.include/'drm'),HERE/'desktop_link.c','-Wl,-z,defs',
                 '-Wl,-R'+str(self.lib),*(self.lib/n for n in libraries),'-o',target)
        self.run(self.base,'elfdump','-d',target)
        self.run(self.base,'/usr/gnu/bin/nm','-D','--undefined-only',target)
        self.run(self.base,'elfdump','-d',self.lib/'libgallium-26.2.7.so')
        imports=sp.check_output(['elfdump','-d',target],text=True,env=self.env).splitlines()
        needed=[line.split()[-1] for line in imports if 'NEEDED' in line]
        if not set(libraries)<=set(needed):
            raise ValueError('incomplete link')
        self.record.update(dri=server['drivers'],needed=needed,
            gallium=hashlib.sha256((self.lib/'libgallium-26.2.7.so').read_bytes()).hexdigest(),
            test_elf=hashlib.sha256(target.read_bytes()).hexdigest())

    def execute(self,scope,*,steps=None):
        for key in (plan(scope) if steps is None else steps):
            env=self.env.copy()
            self.record = dict(commands=[],objects={},status='IN PROGRESS')
            self.rows[key]=self.record
            path=self.evidence/('r8-'+key+'.log')
            print('begin',key,flush=True)
            with path.open('w') as self.log:
                try:
                    if key in X_DEPS:
                        self.xdep(key)
                    else:
                        getattr(self,key)()
                except Exception as exc:
                    self.record.update(status='FAIL',error=str(exc),rc=getattr(exc,'returncode',None))
                    traceback.print_exc(file=self.log)
                else:
                    self.record.update(status='PASS',rc=0)
                finally:
                    self.env=env
            self.record['log_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
            print(key,self.record['status'],self.record.get('error',''),flush=True)
            (self.evidence/'r8-trials.json').write_text(json.dumps(self.rows,indent=2)+'\n')


if __name__=='__main__':
    base, ev = map(Path,sys.argv[1:3])
    if platform.system()!='SunOS' or base!=Path('/var/tmp/oi-gpu.native/components'):
        sys.exit('private SunOS guest required')
    os.environ.setdefault('LD_LIBRARY_PATH_64','/usr/gcc/14/lib/amd64')
    inputs.verify_recipes(base)
    Suite(base,ev).execute(sys.argv[3])
