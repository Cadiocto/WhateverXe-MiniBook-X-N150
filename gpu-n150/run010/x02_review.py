"""Reproduce the X02 client failure from the unmodified guest transcripts."""
from pathlib import Path
import json,re,sys
import inspect10 as a
from full10 import check,sha


def review(ev):
    def read(name):return (ev/name).read_text(errors='replace')
    load=a.inspect9.load
    check(load(ev/'request.json')['stage']=='R10-X02' and
          load(ev/'status.json')['execution']=='FAIL' and
          load(ev/a.FILE)['error']=='ValueError restart','X02 verdict')
    try:a.audit(ev)
    except ValueError as exc:check(str(exc)=='restart','X02 failed before restart '+str(exc))
    else:raise ValueError('incomplete X02 accepted')
    proof=a.inspect9.audit(ev,session=True)
    data=load(ev/'r10-session.json')
    check(not data['runs'] and read('r10-1-ready')=='910\n' and
          'r10-1-client.log premature exit 1' in read('r10-session.log') and
          not (ev/'r10-2-ready').exists(),'unfinished session')
    log=read('r10-1-Xorg.log')
    calls=re.findall(r'RUN010 (\w+)',log)
    check(calls=='accept init id callbacks locality poll listen'.split() and
          '/* #undef XSERVER_DTRACE */' in read('xorg-dix-config.h.txt') and
          'Failed to open protocol names file' not in log and 'Unable to locate/open config directory' not in log
          and 'Caught signal' not in log and 'Server terminated successfully (0)' in log,'connection')
    a.server10.local_descriptors(read('r10-1-server.files'))
    a.server10.module_path(log,a.M/'lib/xorg/modules',legacy=True)
    a.server10.credentials(read('r10-1-server.uid'),56106,60001)
    libs=a.loaded(read('r10-1-server.libs'),['lib/libGL.so.1','lib/libgallium-26.2.7.so',
          'lib/libdrm.so.2','lib/dri/swrast_dri.so','lib/xorg/modules/input/void_drv.so',
          'lib/xorg/modules/drivers/dummy_drv.so','lib/xorg/modules/extensions/libglx.so',
          'lib/xorg/modules/libglamoregl.so'])
    lines=read('r10-1-client.log')
    ext={k:int(v) for k,v in re.findall(r'^EXT (\S+) ([01])$',lines,re.M)}
    check('SERVER 12101025 uid=60001' in lines and
          ext==dict(XKEYBOARD=1,XTEST=1,GLX=1,Present=1,DRI3=0,Composite=1,RANDR=1)
          and 'XKB version=1.0' in lines and 'k->compat->num_si > 0' in lines,'client')
    keyboard=ev/'r10-1-generated.xkm'
    a.server10.keyboard(keyboard.read_bytes())
    trace=read('r10-1-compiler.log').splitlines()
    check(len(trace)==26 and trace[:13]==trace[13:] and trace[0]==str(a.M/'bin/xkbcomp.real') and
          trace[12]==str(a.M/'var/xkb/server-910.xkm') and
          keyboard.read_bytes()==(ev/'r10-full-0.xkm').read_bytes() and
          'generated.xkm differ: char 33, line 1' in read('r10-1-console.log') and
          "Couldn't compile keymap" in log,'second compile')
    count=a.server10.hosted(read('hosted.log'))
    check(count==113 and len(load(ev/'r8-trials.json'))==27,'tests')
    return dict(result='FAIL',hosted=count,stages=27,steps=calls,extensions=ext,compiled=2,
                match=sha(keyboard),first_difference=33,full=data['full'],server_rc=0,client_rc=1,
                paths=a.b.paths(proof['glx']['config']),mate=data['mate'],libraries=libs,abi=data['abi'],
                warnings=proof['warnings'],media=proof['media']['graph'],bindings=proof['bindings'],
                driver_load='NOT TESTED')


if __name__=='__main__':
    print(json.dumps(review(Path(sys.argv[1])),indent=2,sort_keys=True))
