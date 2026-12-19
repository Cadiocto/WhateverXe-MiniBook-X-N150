"""One private stack, two servers built from the same upstream release."""
from pathlib import Path
import os,platform,sys,traceback
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run010'))
import build10,client11,native11
from build10 import c


class Profiles(build10.Session):
    desktop11=True
    stages=('R11-N01','R11-N02',)

    def run(self,cwd,*args):
        if cwd==self.base/'xorg-server-21.1.25' and args[0]=='./configure':
            native11.capture(self,cwd,args)
        if build10.HERE/'client10.c' in args:
            client=self.base/'client11.c'
            client11.generate(client)
            args=tuple(client if v==build10.HERE/'client10.c' else v for v in args)
            args+=('-I'+str(HERE),'-lxcb-present','-lxcb')
        return super().run(cwd,*args)


def main():
    base,ev=map(Path,sys.argv[1:3])
    if platform.system()!='SunOS' or base!=c.ROOT or sys.argv[3:]!=['PROFILES']:
        sys.exit('disposable OpenIndiana guest only')
    os.environ.setdefault('LD_LIBRARY_PATH_64','/usr/gcc/14/lib/amd64')
    c.build.inputs.verify_recipes(base)
    b=Profiles(base,ev)
    b.execute('UNIFIED',steps=c.STEPS)
    if all(b.rows[k]['status']=='PASS' for k in ['xorg','server9','mesa','relocate']):
        for name,run in [('native11',lambda:native11.build(b)),('r10-session',b.session)]:
            b.record=dict(commands=[])
            with (ev/(name+'.log')).open('w') as b.log:
                try:
                    print('begin',name,flush=True)
                    if name=='r10-session':
                        import shlex
                        try:
                            flags=b.capture('pkg-config','--cflags','--libs','gtk+-3.0')
                            b.run(base,'gcc','-m64',HERE/'tray11.c',*shlex.split(flags),'-lX11','-o',base/'tray11')
                        except Exception:
                            traceback.print_exc(file=b.log)
                    run()
                except Exception:
                    traceback.print_exc(file=b.log)
                    print(name,'failed, preserve evidence and run independent checks',flush=True)
                else:print(name,'finished',flush=True)

if __name__=='__main__':main()
