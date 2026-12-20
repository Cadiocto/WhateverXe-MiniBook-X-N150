"""Third, isolated VM-only seat. Same ABI, full DDX, two named pipes."""
from pathlib import Path
import os,json,shutil,subprocess as sp,traceback
import inputs11,session10 as s
from git11 import sha,read,require
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'run011'
RULE=read(HERE.parent/'evidence/run011/integration-sources.json')['pad-rule']
ROOT=s.ROOT
HOME=ROOT/'fifo12'
P=ROOT/'prefix'
MOD='lib/xorg/modules'


def select(records):
    """Match the two predicates of the pinned .fdi, then apply the VM-only option."""
    keys=('info.solaris.driver','solaris.devfs_path')
    target=RULE['match']
    paths=set()
    out=[]
    for row in records:
        path=row['input.device']
        if path in paths:raise ValueError('duplicate device')
        paths.add(path)
        exact=all(row.get(k)==target[k] for k in keys)
        if exact:
            require(path==target['input.device'] and row.get('input.x11_driver')=='mouse','identity')
            require(row==target,'HAL option drift')
        else:
            require(path!=target['input.device'],'ambiguous pad')
        opts={k.split('.',2)[2]:v for k,v in row.items() if k.startswith('input.x11_options.')}
        require('PreserveButtonEdges' not in opts,'unexpected policy')
        if exact:
            require(opts['Protocol']=='VUID' and opts['RelToAbs']=='0','relative only')
            opts['PreserveButtonEdges']='1'
        out.append(opts)
    return out


def configure(conf):
    pad=RULE['match']
    usb={'input.device':'virtual-usb','input.x11_options.Protocol':'VUID',
         'input.x11_options.RelToAbs':'0','input.x11_options.Emulate3Buttons':'false'}
    opts=select([pad,usb])
    items=[]
    for name,key,values in zip(('FixturePad','FixtureUSB'),('pad','usb'),opts):
        items.extend(['Section "InputDevice"',f'    Identifier "{name}"','    Driver "mouse"',
                      f'    Option "Device" "{HOME/key}"'])
        items.extend(f'    Option "{k}" "{v}"' for k,v in values.items())
        items.extend(['    Option "ZAxisMapping" "4 5"','EndSection'])
    anchor='    InputDevice "VirtualPointer" "CorePointer"'
    require(conf.count(anchor)==1,'layout')
    data=conf.replace(anchor,anchor+'\n    InputDevice "FixturePad" "SendCoreEvents"\n    InputDevice "FixtureUSB" "SendCoreEvents"')
    require('/dev/' not in data,'physical path')
    return data+'\n'+'\n'.join(items)+'\n'


def adapter(source):
    def edit(key,replacement):
        nonlocal source
        require(source.count(key)==1,'fixture insertion '+key)
        source=source.replace(key,replacement)
    anchor='static int\nvuidMouseProc(DeviceIntPtr pPointer, int what)\n{'
    edit(anchor,'#include "replay12.h"\n'+anchor)
    anchor='    case DEVICE_ON:\n        ret = pVuidMse->wrapped_device_control(pPointer, DEVICE_ON);'
    edit(anchor,'    case DEVICE_ON:\n        return on12(pInfo,pPointer);')
    # Remove the unreachable serial/STREAMS setup from this build only.
    a=source.index('        return on12(pInfo,pPointer);')+len('        return on12(pInfo,pPointer);')
    z=source.index('    case DEVICE_CLOSE:',a)
    source=source[:a]+'\n\n'+source[z:]
    anchor='        n = read(pInfo->fd, pBuf, sizeof(Firm_event));'
    edit(anchor,anchor+"""
        if (n==sizeof(Firm_event) && pVuidMse->event.id==0 &&
            pVuidMse->event.value==1234567) {
            errno=ENODEV;
            n=-1;
        }""")
    return source


def build(b):
    import module9, profiles11
    folder=ROOT/inputs11.MOUSE/'src'
    path=folder/'sun_mouse.c'
    shutil.copyfile(HERE/'replay12.h',folder/'replay12.h')
    path.write_text(adapter(path.read_text()))
    b.run(folder,'gmake','-j2','V=1')
    b.run(ROOT,'gcc','-std=gnu11','-m64','-D__EXTENSIONS__',HERE/'xi12.c',
          '-lXi','-lX11','-o',P/'bin/xi12')
    target=P/'fixture/input/mouse_drv.so'
    target.parent.mkdir(parents=True)
    shutil.copyfile(folder/'.libs/mouse_drv.so',target)
    require(b'RUN012 edges=' in target.read_bytes() and
            b'RUN012 edges=' not in (P/MOD/'input/mouse_drv.so').read_bytes(),'fixture identity')
    return module9.record(target.name,target.read_bytes(),profiles11.DDX[target.name])


def run(b,u,result):
    require(not any(os.path.lexists(f) for f in s.SOCKETS),'display in use')
    uid=u.pw_uid
    cred=dict(user=uid,group=u.pw_gid,extra_groups=[])
    HOME.mkdir(mode=0o700)
    auth=HOME/'.Xauthority'
    auth.write_bytes(s.cookie())
    auth.chmod(0o600)
    for k in ('pad','usb'):os.mkfifo(HOME/k,0o600)
    for f in [HOME,*HOME.iterdir()]:os.chown(f,uid,u.pw_gid)
    ev=b.evidence
    env=dict(PATH=str(P/'bin')+':/usr/bin:/usr/sbin',LC_ALL='C',HOME=str(HOME),XAUTHORITY=str(auth),
             LD_BIND_NOW='1',LD_LIBRARY_PATH_64=str(b.lib),LIBGL_ALWAYS_SOFTWARE='1',
             GALLIUM_DRIVER='softpipe',LIBGL_DRIVERS_PATH=str(b.lib/'dri'))
    ready=ev/'fixture12.ready'
    with ready.open('xb') as fd,(ev/'fixture12-server.log').open('wb') as log:
        args=list(map(str,[P/'bin/Xorg',':910','-displayfd',fd.fileno(),'-auth',auth,'-nolisten','tcp',
            '-seat','run012','-noreset','-config',P/'fixture.conf','-configdir',P/'conf.d',
            '-logfile',HOME/'Xorg.log','-logverbose','6','-verbose','4','-fp','built-ins',
            '-modulepath',str(P/'fixture')+','+str(P/MOD)]))
        result.update(args=args,uid=uid)
        proc=sp.Popen(args,stdin=sp.DEVNULL,stdout=log,stderr=sp.STDOUT,env=env,cwd=HOME,
                      pass_fds=(fd.fileno(),),start_new_session=True,**cred)
        try:
            result['pid']=proc.pid
            s.until(proc,ready,b'910\n')
            for tool in ('pcred','pldd','pfiles'):
                (ev/f'fixture12-{tool}.log').write_bytes(sp.check_output(['/usr/bin/'+tool,str(proc.pid)],timeout=15))
            with (ev/'xi12.log').open('wb') as out:
                result['client']=sp.run([P/'bin/xi12'],env=dict(env,DISPLAY=':910'),cwd=HOME,
                    stdout=out,stderr=sp.STDOUT,stdin=sp.DEVNULL,timeout=30,**cred).returncode
        finally:
            result['server']=s.stop(proc)
            auth.unlink(missing_ok=True)
            if (HOME/'Xorg.log').is_file():shutil.copyfile(HOME/'Xorg.log',ev/'fixture12-Xorg.log')
    require(not any(os.path.lexists(f) for f in s.SOCKETS),'display in use')


def check(ev):
    import server10
    r=read(ev/'fixture12.json')
    if 'error' in r:return dict(result='BLOCKED',reason=r['error'])
    raw=(ev/'fixture12-Xorg.log').read_text(errors='replace')
    text=(ev/'xi12.log').read_text(errors='replace')
    server10.credentials((ev/'fixture12-pcred.log').read_text(),r['pid'],r['uid'])
    server10.local_descriptors((ev/'fixture12-pfiles.log').read_text())
    loaded=str(P/'fixture/input/mouse_drv.so') in (ev/'fixture12-pldd.log').read_text().splitlines()
    replay=loaded and all(raw.count(msg)==1 for msg in (
        'RUN012 fixture=pad edges=1','RUN012 fixture=usb edges=0','RUN012 edges=82944 ordered=1'))
    ok=(replay and r['client']==r['server']==0 and 'VUID XI2 double right drag wheel peer ENODEV PASS' in text
        and 'Device no longer present - removing' in raw)
    if read(ev/'request.json')['stage']!='R12-J01':
        from jointgate12 import sequence, thread_errno
        ok = (ok and 'Read error:' not in raw and sequence(text) and
              thread_errno((ev/'mouse_drv.so-imports').read_text()))
    return dict(result='PASS' if ok else 'FAIL',replay=replay,loaded=loaded,client=r['client'])
