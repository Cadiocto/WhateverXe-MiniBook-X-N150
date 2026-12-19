"""Reproduce the two independent X01 failures and the positive component checks."""
from pathlib import Path
import json,sys
import inspect10 as a
from full10 import check


def review(ev):
    def read(name):return (ev/name).read_text(errors='replace')
    load=a.inspect9.load
    check(load(ev/'request.json')['stage']=='R10-X01' and
          load(ev/'status.json')['execution']=='FAIL','retain X01')
    old=load(ev/'r10-review.json')
    check(old['failed']==['audit'] and "invalid literal for int() with base 10: 'X01'" in old['error'],
          'original parser error')
    try:a.audit(ev)
    except ValueError as exc:check(str(exc)=='restart','failed before session '+str(exc))
    else:raise ValueError('incomplete X01 accepted')
    proof=a.inspect9.audit(ev,session=True)
    data=load(ev/'r10-session.json')
    log=read('r10-1-Xorg.log')
    check(not data['runs'] and read('r10-1-ready')=='910\n' and
          'e/r/suid=60001' in read('r10-1-server.uid') and
          'GLX: Initialized DRISWRAST GL provider' in log and
          'EstablishNewConnections+0x140' in log and 'Caught signal 11' in log and
          'Server terminated with error (1)' in log and
          'VendorRelease(d)' in read('r10-1-client.log') and
          'r10-1-client.log premature exit 1' in read('r10-session.log') and
          not (ev/'r10-2-ready').exists(),'connection failure')
    check('sockname: AF_UNIX /tmp/.X11-unix/X910' in read('r10-1-server.files'),'local socket')
    libs=a.loaded(read('r10-1-server.libs'),['lib/libGL.so.1','lib/libgallium-26.2.7.so',
          'lib/libdrm.so.2','lib/dri/swrast_dri.so','lib/xorg/modules/input/void_drv.so',
          'lib/xorg/modules/drivers/dummy_drv.so','lib/xorg/modules/extensions/libglx.so',
          'lib/xorg/modules/libglamoregl.so'])
    a.server10.module_path(log,a.M/'lib/xorg/modules',legacy=True)
    a.server10.local_descriptors(read('r10-1-server.files'))
    raw=(ev/'r10-1-generated.xkm').read_bytes()
    check(b'pc+us+inet(pc105)' in raw and b'English (US)' in raw and b'Russian' not in raw,
          'forced initial US')
    a.server10.keyboard((ev/'r10-full-0.xkm').read_bytes())
    warnings=proof['warnings']
    check(warnings['groups']=={'-Wchar-subscripts':6} and
          [(r[0],r[1]) for r in warnings['sites']]==[('gallium/drivers/softpipe/sp_setup.c',k)
          for k in (789,795,1056,1062,1173,1179)],'new warnings only')
    return dict(result='FAIL',before=old,after='restart rejected',warnings=warnings,paths=a.b.paths(
                proof['glx']['config']),mate=data['mate'],libraries=libs,abi=data['abi'],full=data['full'],
                media=proof['media']['graph'],bindings=proof['bindings'],driver_load='NOT TESTED')


if __name__=='__main__':
    print(json.dumps(review(Path(sys.argv[1])),indent=2,sort_keys=True))
