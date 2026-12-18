"""F-only native follow-up. Every library lives in a fresh private prefix."""
from pathlib import Path
import contextlib
import os
import platform
import sys
from components import Trial
import gmm_oi


class Focus(Trial):
    def gmmlib(self):
        target = self.evidence/'gmm-edits.txt'
        with target.open('w') as stream, contextlib.redirect_stdout(stream):
            gmm_oi.patch(self.base/'gmm')
        if target.read_bytes()!=(Path(__file__).resolve().parents[1]/
                                  'evidence/run007/gmm-edits.txt').read_bytes():
            raise ValueError('GmmLib source mismatch')
        super().gmmlib()
        self.check_elf(self.lib/'libigdgmm.so.12','libigdgmm.so.12','InitializeGmm')
        self.run(self.base,'pkg-config','--atleast-version=12.0.0','igdgmm')

    def va_x11(self):
        # Independent output directory, never install over the controlled DRM build.
        dest = self.base/'va-x-build'
        self.run(self.base,'meson','setup',dest,self.base/'libva','--prefix='+str(self.prefix),
                 '--libdir=lib','--wrap-mode=nodownload','-Dwith_x11=yes','-Dwith_glx=yes',
                 '-Dwith_wayland=no','-Ddisable_drm=false')
        self.run(dest,'ninja','-j2')
        for soname, symbol in [('libva-x11.so.2','vaGetDisplay'),('libva-glx.so.2','vaGetDisplayGLX')]:
            self.check_elf(dest/'va'/soname,soname,symbol)

    def mesa(self):
        paths = []
        for source,package in [('mako-1.4.3','mako'),('markupsafe-3.0.4','markupsafe'),
                               ('pyyaml-6.0.3','yaml'),('packaging-26.3','packaging')]:
            folders = [p for p in (self.base/source).rglob(package) if (p/'__init__.py').is_file()]
            if len(folders)!=1:
                raise ValueError('Python module '+package)
            paths.append(str(folders[0].parent))
        self.env['PYTHONPATH'] = ':'.join(paths)
        try:
            self.run(self.base,'python3.14','-c',
                     'import mako,markupsafe,yaml,packaging.version; print(mako.__version__,yaml.__version__)')
            super().mesa()
        finally:
            del self.env['PYTHONPATH']

    def xorg(self):
        macros = self.base/'util-macros-1.20.2'
        self.run(macros,'./configure','--prefix='+str(self.prefix))
        self.run(macros,'gmake')
        self.run(macros,'gmake','install')
        self.env['ACLOCAL_PATH'] = str(self.prefix/'share/aclocal')
        self.env['PKG_CONFIG_PATH'] = str(self.prefix/'share/pkgconfig')+':'+self.env['PKG_CONFIG_PATH']
        self.run(macros,'pkg-config','--exact-version=1.20.2','xorg-macros')
        super().xorg()


if __name__=='__main__':
    if platform.system()!='SunOS' or Path(sys.argv[1])!=Path('/var/tmp/oi-gpu.native/components'):
        sys.exit('disposable OI build directory required')
    os.environ.setdefault('LD_LIBRARY_PATH_64','/usr/gcc/14/lib/amd64')
    Focus(Path(sys.argv[1]),Path(sys.argv[2])).build()
