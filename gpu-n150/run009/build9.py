"""One private prefix, no PCI devices, no system installation and no X server startup."""
from pathlib import Path
import hashlib,json
import os
import platform
import subprocess as sp
import sys
import contract as c
from contract import require,build,HERE
import provider,mesa9,source9


class Unified(build.Suite):
    stages=('R9-U01','R9-U02','R9-U03','R9-U04','R9-U05')

    def __init__(self,base,ev):
        super().__init__(base,ev)
        self.stage=json.loads((ev/'request.json').read_text())['stage']
        require(self.stage in self.stages,'unknown job')

    def inventory(self):
        super().inventory()
        if self.stage!='R9-U01':
            # Before any private library exists. Only installed IPS manifests.
            src=sp.check_output(['python3','-B',HERE/'identity9.py','guest'],
                                cwd=self.base,env=self.env,timeout=320)
            self.record['identity9']=hashlib.sha256(src).hexdigest()
            (self.evidence/'r9-identity.json').write_bytes(src)
            print('VM IPS files',json.loads(src)['guest_files'],file=self.log)

    def run(self,cwd,*args):
        if cwd==self.base/'xorg-server-21.1.25' and args[0]=='gmake':
            args+=('V=1',)
        super().run(cwd,*args)

    def capture(self,*args,allow=False):
        line=list(map(str,args))
        self.record['commands'].append(line)
        print('\n'+str(self.base)+' $ '+repr(line),file=self.log,flush=True)
        p=sp.run(line,cwd=self.base,env=self.env,stdout=sp.PIPE,stderr=sp.STDOUT,
                 text=True,errors='replace',timeout=150)
        print(p.stdout,end='\n',file=self.log,flush=True)
        if allow:
            return dict(rc=p.returncode,text=p.stdout)
        p.check_returncode()
        return p.stdout

    def pc_check(self,pkgs):
        data=self.record['private_pc']={}
        for name in pkgs:
            data[name]={k:self.capture('pkg-config',opt,name).strip() for k,opt in
                [('version','--modversion'),('dir','--variable=pcfiledir'),
                 ('lib','--variable=libdir'),('cflags','--cflags'),('libs','--libs')]}
        c.check_pc(data,self.prefix,pkgs)

    def patches(self,src,folder,count,level):
        super().patches(src,folder,count,level)
        if src.name=='mesa-26.2.7':
            with (self.evidence/'r9-mesa-edits.diff').open('w') as stream:
                mesa9.apply(src,stream,build.port.edit)
                if (self.stage.startswith(('R10-X','R11-N','R12-')) or self.stage>='R9-U04'):
                    import fini9
                    self.record['finalizer']=fini9.apply(src,stream,build.port.edit)
                    print('Finalizer context.c',self.record['finalizer'],file=self.log)

    def xdep(self,key):
        if (self.stage.startswith(('R10-X','R11-N','R12-')) or self.stage>='R9-U05') and key=='libxkbfile':
            import xkm_writer9
            with (self.evidence/'r9-xkm.diff').open('w') as stream:
                self.record['writer']=xkm_writer9.apply(self.src(key),stream,build.port.edit)
            print('XKM writer',self.record['writer'],file=self.log)
        super().xdep(key)

    def xorg(self):
        self.pc_check(c.PC)
        super().xorg()

    def server9(self):
        src=self.base/'xorg-server-21.1.25'
        root=src/'hw/xfree86'
        glx=root/c.MODULES['lib/xorg/modules/extensions/libglx.so']
        self.run(root,'elfdump','-d',glx)
        self.run(root,'/usr/gnu/bin/nm','-D','--defined-only',glx)
        self.run(root,'/usr/gnu/bin/nm','-D','--undefined-only',glx)
        self.run(root,'/usr/gnu/bin/nm','-D','--defined-only',root/'Xorg')
        self.record['glx']=hashlib.sha256(glx.read_bytes()).hexdigest()
        self.record['abi']=source9.abi(root/'common/xf86Module.h')
        self.record['config']={p.name:[s for s in p.read_text().splitlines()
            if s.startswith('#define ') and any(n in s for n in ('XKB','XKM','MODULE_PATH','DRI_'))]
            for p in (src/'include').glob('*config.h')}
        self.record['server']=source9.references(src,source9.ANCHORS)
        self.record['client']=source9.references(self.base/'mesa-26.2.7',source9.MESA)
        if self.stage!='R9-U01':
            import module9
            modules={Path(name).name:module9.record(Path(name).name,(root/src).read_bytes())
                     for name,src in c.MODULES.items() if name.endswith('.so')}
            self.record['elf_abi']=modules
            print('ELF module versions',json.dumps(modules,sort_keys=True),file=self.log)
            module9.check(modules,{**self.rows['xorg']['elf'],'libglx.so':self.record['glx']})
        dest=self.base/'map9.xkm'
        self.run(self.base,self.prefix/'bin/xkbcomp','-w','0','-xkm',HERE/'map9.xkb',dest)
        require(dest.stat().st_size>64,'XKB')
        self.record['xkm']=hashlib.sha256(dest.read_bytes()).hexdigest()

        if (self.stage.startswith(('R10-X','R11-N','R12-')) or self.stage>='R9-U05'):
            import xkm_writer9
            self.record['xkm_series']=xkm_writer9.measure(self,'server9')

    def va_x11(self):
        self.pc_check(c.PC)
        super().va_x11()

    def prepare_media_capabilities(self):
        if self.stage=='R9-U01':
            return False
        import cap9
        with (self.evidence/'r9-capabilities.diff').open('w') as f:
            self.record['capabilities']=cap9.apply(self.base/'media',build.port.edit,f,self.env)
        print('Intel capabilities',self.record['capabilities'],file=self.log)
        return True

    def cmake(self,name,*opts):
        if name=='media':
            with (self.evidence/'r9-provider.diff').open('w') as f:
                provider.adapt(self.base/name,build.port.edit,f)
        return super().cmake(name,*opts)

    def uapi(self):
        super().uapi()
        self.run(self.base,'g++','-std=c++17','-Wall','-Werror','-m64','-D__EXTENSIONS__',
                 '-I'+str(self.base/'probe-include'),'-I'+str(self.include/'drm'),
                 HERE/'layout9.cpp','-o',self.base/'layout9')
        self.run(self.base,self.base/'layout9')

        if self.stage!='R9-U01':
            import lfp_checks
            self.run(self.base,'gcc','-std=c11','-m64','-D__EXTENSIONS__','-Wall','-Wextra',
                     '-Wconversion','-Werror','-pedantic',HERE/'lfp9.c',HERE/'lfp_test.c',
                     '-o',self.base/'lfp9')
            self.record['lfp']=sp.check_output([self.base/'lfp9'],env=self.env,cwd=self.base,
                input=lfp_checks.vectors(),timeout=60).decode('ascii').strip()
            print(self.record['lfp'],file=self.log)

    def interlock(self):
        self.pc_check({**c.PC,**c.VA})
        if self.stage!='R9-U01':
            # The X11 build installs libva and libva-drm a second time.
            # Identify the installed files after that transaction.
            names=[*c.LIBS,'libigdgmm.so.12']
            self.record['installed']={name:hashlib.sha256((self.lib/name).read_bytes()).hexdigest()
                                      for name in names}
            print('Installed stack',json.dumps(self.record['installed'],sort_keys=True),file=self.log)
            for name in ('libva.so.2','libva-drm.so.2'):
                self.run(self.base,'elfdump','-d',self.lib/name)
        joint=self.base/'joint9.so'
        self.run(self.base,'gcc','-fPIC','-shared','-std=gnu11','-m64','-H',
                 '-D__EXTENSIONS__','-D_POSIX_PTHREAD_SEMANTICS','-I'+str(self.include),
                 '-I'+str(self.include/'drm'),HERE/'check9.c','-Wl,-z,defs',
                 *(self.lib/n for n in c.LIBS),'-o',joint)
        self.run(self.base,'elfdump','-d',joint)
        self.run(self.base,'/usr/gnu/bin/nm','-D','--undefined-only',joint)
        self.run(self.base,'gcc','-std=gnu11','-m64','-Wall','-Werror',
                 *(['-DTRACE_CLOSE'] if (self.stage.startswith(('R10-X','R11-N','R12-')) or self.stage>='R9-U04') else []),HERE/'load9.c',
                 '-ldl','-o',self.base/'loader9')
        with (self.evidence/'r9-links.txt').open('w') as file:
            for d in ['mesa-26.2.7-build','va-x-build']:
                text=sp.check_output(['ninja','-t','commands'],cwd=self.base/d,env=self.env,text=True)
                for line in text.splitlines():
                    if ' -o ' in line and ' -shared ' in line:
                        print(line,file=file)
        probe=self.base/'link9.cpp'
        probe.write_text('int main(){return 0;}\n')
        for k,arg in [('control',''),('relro',',-z,relro')]:
            self.record[k]=self.capture('g++','-m64','-Wl,-z,fatal-warnings'+arg,
                                         probe,'-o',self.base/('link9-'+k),allow=True)
        self.capture('/usr/bin/ld','-V',allow=True)
        require(not self.record['control']['rc'],'link control')

    def relocate(self):
        import relocate
        relocate.measure(self)


if __name__=='__main__':
    base,ev=map(Path,sys.argv[1:3])
    if platform.system()!='SunOS' or base!=c.ROOT or sys.argv[3:]!=['UNIFIED']:
        sys.exit('private SunOS unified guest required')
    os.environ.setdefault('LD_LIBRARY_PATH_64','/usr/gcc/14/lib/amd64')
    build.inputs.verify_recipes(base)
    Unified(base,ev).execute('UNIFIED',steps=c.STEPS)
