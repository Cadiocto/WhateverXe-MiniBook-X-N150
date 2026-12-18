"""Experimental native component builds. No X server, device or driver startup."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
import sys

ORDER = ('libdrm','ninja','libva','gmmlib','media','mesa','xorg')


class Trial:
    def __init__(self, base, evidence):
        self.base, self.evidence = base, evidence
        self.prefix = base/'prefix'
        self.lib = self.prefix/'lib'
        self.include = self.prefix/'include'
        self.pc = self.lib/'pkgconfig'
        self.pc.mkdir(parents=True)
        self.include.mkdir()
        pc = str(self.pc)+':/usr/lib/amd64/pkgconfig:/usr/share/pkgconfig'
        self.env = dict(PATH=str(base/'ninja')+':/usr/gcc/14/bin:/usr/gnu/bin:/usr/bin:/usr/sbin',
                        HOME=str(base), LD_LIBRARY_PATH_64=os.environ['LD_LIBRARY_PATH_64'],
                        LC_ALL='C', CC='gcc', CXX='g++',
                        PKG_CONFIG_LIBDIR=pc, PKG_CONFIG_PATH=pc,
                        CFLAGS='-m64 -D__EXTENSIONS__ -D_POSIX_PTHREAD_SEMANTICS',
                        CXXFLAGS='-m64 -D__EXTENSIONS__ -D_POSIX_PTHREAD_SEMANTICS',
                        LDFLAGS='-m64', CMAKE_PREFIX_PATH=str(self.prefix))
        self.rows = {}

    def run(self, cwd, *args):
        line = [str(x) for x in args]
        self.record['commands'].append(line)
        self.log.write('\n'+str(cwd)+' $ '+repr(line)+'\n')
        self.log.flush()
        sp.run(line, cwd=cwd, env=self.env, stdout=self.log, stderr=sp.STDOUT,
               check=True, timeout=1200)

    def check_elf(self, file, soname, symbol):
        if file.read_bytes()[:6] != b'\x7fELF\x02\x01':
            raise ValueError('not ELF64 LSB')
        dyn = sp.check_output(['elfdump','-d',file],text=True)
        syms = sp.check_output(['/usr/gnu/bin/nm','-D','--defined-only',file],text=True)
        self.log.write(dyn+'\n')
        if not any('SONAME' in s and s.split()[-1]==soname for s in dyn.splitlines()):
            raise ValueError('SONAME '+soname)
        if symbol not in {s.split()[-1].split('@')[0] for s in syms.splitlines() if s.split()}:
            raise ValueError('missing symbol '+symbol)
        self.record['objects'][soname] = dict(symbol=symbol,
            needed=[s.split()[-1] for s in dyn.splitlines() if 'NEEDED' in s],
            sha256=hashlib.sha256(file.read_bytes()).hexdigest())

    def patches(self, src, folder, count, level):
        series = sorted((self.base/folder).glob('*.patch'))
        if len(series) != count:
            raise ValueError('patch count '+str(len(series)))
        for patch in series:
            self.run(src,'/usr/gnu/bin/patch','--batch','--forward','-p'+str(level),'-i',patch)

    def libdrm(self):
        src = self.base/'libdrm-2.4.134'
        port = self.base/'drmport/usr/src'
        common = port/'lib/libdrm/common'
        self.patches(src,port/'common/libdrm/patches',10,1)
        for name in ('drm.h','drm_mode.h','drm_fourcc.h','drm_sarea.h','i915_drm.h'):
            self.run(src,'cmp',src/'include/drm'/name,port/'uts/common/drm'/name)
        self.run(src,'python3','gen_table_fourcc.py','include/drm/drm_fourcc.h',
                 'generated_static_table_fourcc.h')
        so = self.lib/'libdrm.so.2'
        self.run(src,'gcc','-m64','-O2','-fPIC','-shared','-Wl,-z,defs','-Wl,-h,libdrm.so.2',
                 '-D_FILE_OFFSET_BITS=64','-D_LARGEFILE_SOURCE','-DHAVE_ALLOCA_H',
                 '-DMAJOR_IN_MKDEV','-D__EXTENSIONS__','-D_POSIX_PTHREAD_SEMANTICS',
                 '-I.','-Iinclude/drm','-I'+str(common),'-I'+str(port/'uts/common'),
                 'xf86drm.c','xf86drmHash.c','xf86drmRandom.c','xf86drmSL.c','xf86drmMode.c',
                 common/'sun_devinfo.c',common/'sun_ioctl.c','-lm','-ldevinfo','-lc','-o',so)
        self.check_elf(so,so.name,'drmModeGetResources')
        (self.lib/'libdrm.so').symlink_to(so.name)
        shutil.copytree(src/'include/drm',self.include/'drm')
        for h in ('xf86drm.h','xf86drmMode.h'):
            shutil.copy(src/h,self.include/h)
        (self.pc/'libdrm.pc').write_text(f'prefix={self.prefix}\nlibdir={self.lib}\n'
            f'includedir={self.include}\nName: libdrm\nDescription: private OI core\nVersion: 2.4.134\n'
            f'Libs: -L{self.lib} -R{self.lib} -ldrm\nCflags: -I{self.include} -I{self.include}/drm\n')
        self.run(src,'pkg-config','--exact-version=2.4.134','libdrm')

    def ninja(self):
        src = self.base/'ninja'
        if not shutil.which('ninja',path=self.env['PATH']):
            self.run(src,'python3','configure.py','--bootstrap')
        self.run(src,'ninja','--version')

    def meson(self, src, *options):
        dest = self.base/(src.name+'-build')
        self.run(self.base,'meson','setup',dest,src,'--prefix='+str(self.prefix),
                 '--libdir=lib','--wrap-mode=nodownload',*options)
        self.run(dest,'ninja','-j2')
        return dest

    def libva(self):
        dest = self.meson(self.base/'libva','-Dwith_x11=no','-Dwith_wayland=no',
                          '-Dwith_glx=no','-Ddisable_drm=false')
        for name, sym in [('libva.so.2','vaInitialize'),('libva-drm.so.2','vaGetDisplayDRM')]:
            self.check_elf(dest/'va'/name,name,sym)
        self.run(dest,'meson','install','--no-rebuild')

    def cmake(self, name, *options):
        dest = self.base/(name+'-build')
        self.run(self.base,'cmake','-S',name,'-B',dest,'-G','Unix Makefiles',
                 '-DCMAKE_MAKE_PROGRAM=/usr/bin/gmake','-DCMAKE_POLICY_VERSION_MINIMUM=3.5',
                 '-DCMAKE_INSTALL_PREFIX='+str(self.prefix),'-DCMAKE_INSTALL_LIBDIR=lib',
                 '-DCMAKE_BUILD_TYPE=Release','-DFETCHCONTENT_FULLY_DISCONNECTED=ON',*options)
        self.run(dest,'cmake','--build','.', '--parallel','2')
        return dest

    def gmmlib(self):
        dest = self.cmake('gmm','-DRUN_TEST_SUITE=OFF')
        self.run(dest,'cmake','--install','.')
        self.run(dest,'pkg-config','--modversion','igdgmm')

    def media(self):
        self.cmake('media','-DENABLE_NONFREE_KERNELS=OFF','-DBUILD_KERNELS=OFF')

    def mesa(self):
        src = self.base/'mesa-26.2.7'
        self.patches(src,'portmesa/components/x11/mesa/patches',22,0)
        self.meson(src,'-Dgallium-drivers=iris','-Dvulkan-drivers=','-Dplatforms=x11',
                   '-Dglx=dri','-Degl=enabled','-Dgbm=enabled','-Dglvnd=disabled',
                   '-Dmesa-clc=enabled','-Dprecomp-compiler=enabled','-Dstatic-libclc=all')

    def xorg(self):
        src = self.base/'xorg-server-21.1.25'
        self.patches(src,'portx/components/x11/xorg-server/patches',34,1)
        self.run(src,'autoreconf','--install','--force')
        self.run(src,'./configure','--prefix='+str(self.prefix),'--disable-install-setuid',
                 '--enable-xorg','--enable-modesetting','--enable-glamor','--enable-dri3',
                 '--enable-glx','--enable-present','--disable-systemd-logind')
        self.run(src,'gmake','-j2')

    def build(self):
        order = ORDER+('va_x11',) if hasattr(self,'va_x11') else ORDER
        for name in order:
            self.record = dict(commands=[],objects={},status='IN PROGRESS')
            self.rows[name] = self.record
            path = self.evidence/('build-'+name+'.log')
            with path.open('w') as self.log:
                try:
                    getattr(self,name)()
                except (sp.CalledProcessError, sp.TimeoutExpired, OSError, ValueError) as e:
                    self.record.update(status='FAIL',error=str(e),rc=getattr(e,'returncode',None))
                    print(e,file=self.log)
                else:
                    self.record.update(status='PASS',rc=0)
            self.record['log_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            print(name,self.record['status'],self.record.get('error',''),flush=True)
            (self.evidence/'components.json').write_text(json.dumps(self.rows,indent=2)+'\n')
        # Inventory completion is distinct from individual porting results.
        if not all(r['commands'] for r in self.rows.values()):
            raise ValueError('incomplete trials')
        if self.rows['libdrm']['status'] != 'PASS' or self.rows['libva']['status'] != 'PASS':
            raise ValueError('mandatory core libraries did not qualify')


if __name__ == '__main__':
    if platform.system()!='SunOS' or Path(sys.argv[1]) != Path('/var/tmp/oi-gpu.native/components'):
        sys.exit('disposable OI build directory required')
    Trial(Path(sys.argv[1]),Path(sys.argv[2])).build()
