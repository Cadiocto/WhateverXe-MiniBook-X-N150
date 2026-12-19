"""One disposable VM. No owner devices, TCP, system Xauthority, or system server."""
import json, os, pwd, re, shutil, signal, stat, struct, subprocess as sp, time
from pathlib import Path
from contract import require, ROOT, RUNTIME
from relocate import MOVED as M
import full10, server10
HERE=Path(__file__).resolve().parent
HOME=M/'home'
KEYS=M/'share/X11/xkb'
AUTH=HOME/'.Xauthority'
SOCKETS=[Path('/tmp/'+x) for x in ('.X910-lock','.X11-unix/X910','.X11-pipe/X910')]
EXTRA=['bin/client10','bin/xkbcomp.real','lib/dri/swrast_dri.so',
       'lib/xorg/modules/input/void_drv.so','lib/xorg/modules/drivers/dummy_drv.so',
       'share/X11/xkb/rules/evdev','virtual.conf']


SESSION_FILES=['lib/xorg/protocol.txt','conf.d/10-isolated.conf']


def check_tree(folder):
    for name in [*RUNTIME,*EXTRA,*SESSION_FILES]:
        path=folder/name
        require(path.is_file() and not path.is_symlink() and path.stat().st_size>0,
                'PRIVATE_MISSING '+name)
    require((folder/'var/xkb').is_dir() and not (folder/'var/xkb').is_symlink(),'PRIVATE_XKM')


def absent():
    for path in (ROOT/'prefix',ROOT/'pack9',*SOCKETS):
        require(not os.path.lexists(path),'not isolated '+str(path))


def cookie():
    def blob(b): return struct.pack('>H',len(b))+b
    return b'\xff\xff'+b''.join(map(blob,[b'',b'910',b'MIT-MAGIC-COOKIE-1',os.urandom(16)]))


def until(p,file,mark):
    deadline=time.monotonic()+40
    while time.monotonic()<deadline:
        if p.poll() is not None: raise ValueError(f'{file.name} premature exit {p.returncode}')
        if file.is_file() and mark in file.read_bytes(): return
        time.sleep(0.1)
    raise TimeoutError(file.name)


def stop(p):
    if p.poll() is None: p.terminate()
    try: return p.wait(timeout=12)
    except sp.TimeoutExpired:
        p.kill()
        p.wait()
        raise


def arguments(descriptor):
    return list(map(str,[M/'bin/Xorg',':910','-displayfd',descriptor,'-auth',AUTH,
        '-nolisten','tcp','-seat','run010','-noreset','-config',M/'virtual.conf','-configdir',M/'conf.d',
        '-logfile',HOME/'Xorg.log','-logverbose','6','-verbose','4','-fp','built-ins',
        '-modulepath',M/'lib/xorg/modules']))


def one(b,index,creds,env,uid):
    absent()
    check_tree(M)
    tag='r10-%d-'%index
    out=lambda name:b.evidence/(tag+name)
    for name in ('Xorg.log','compiler.log','generated.xkm'):
        (HOME/name).unlink(missing_ok=True)
    ready=out('ready')
    with AUTH.open('xb') as f:
        os.fchmod(f.fileno(),0o600)
        if os.getuid()==0: os.fchown(f.fileno(),uid,-1)
        f.write(cookie())
    try:
        # Only the process starting the private server gets the ready descriptor.
        with ready.open('xb') as f,out('console.log').open('wb') as log:
            args=arguments(f.fileno())
            print(args,file=b.log,flush=True)
            server=sp.Popen(args,stdin=sp.DEVNULL,stdout=log,stderr=sp.STDOUT,env=env,cwd=HOME,
                            start_new_session=True,pass_fds=(f.fileno(),),**creds)
            try:
                until(server,ready,b'910\n')
                require(ready.read_bytes()==b'910\n','private display')
                server10.keyboard((HOME/'generated.xkm').read_bytes())
                def proc(tool,p,name):
                    with out(name).open('wb') as stream:
                        sp.run(['/usr/bin/'+tool,str(p.pid)],stdout=stream,stderr=sp.STDOUT,env=env,
                               timeout=15,check=True)
                proc('pldd',server,'server.libs')
                proc('pfiles',server,'server.files')
                proc('pcred',server,'server.uid')
                server10.module_path((HOME/'Xorg.log').read_text(errors='replace'),M/'lib/xorg/modules')
                server10.local_descriptors(out('server.files').read_text())
                with out('client.log').open('wb') as cl:
                    client=sp.Popen([M/'bin/client10'],stdin=sp.PIPE,stdout=cl,stderr=sp.STDOUT,
                                    env=dict(env,DISPLAY=':910'),cwd=HOME,**creds)
                    try:
                        until(client,out('client.log'),b'RGB 255 0 255 PASS')
                        proc('pldd',client,'client.libs')
                        proc('pcred',client,'client.uid')
                        client.communicate(b'q',timeout=15)
                        require(client.returncode==0,'client shutdown')
                    except (ValueError,TimeoutError):
                        stop(client)
                        # Gather an independent renderer result if the input
                        # stage fails. Always propagate the primary failure.
                        if (server.poll() is None and
                            b'INPUT shift caps groups PASS' not in out('client.log').read_bytes()):
                            with out('glx-only.log').open('wb') as trace:
                                result=sp.run([M/'bin/client10','--glx-diagnostic'],input=b'q',
                                    stdout=trace,stderr=sp.STDOUT,env=dict(env,DISPLAY=':910'),
                                    cwd=HOME,timeout=50,**creds)
                                print('diagnostic only rc',result.returncode,file=b.log)
                        raise
                    finally:
                        stop(client)
                        # Keep the desktop result even when a client assertion fails.
                        if getattr(b,'desktop11',False) and server.poll() is None:
                            import desktop11
                            desktop11.run(b,index,creds,env,uid)
                require(server.poll() is None,'server exited with client')
            finally:
                rc=stop(server)
            require(rc==0,'Xorg shutdown '+str(rc))
        absent()
        require(not list((M/'var/xkb').glob('*.xkm')),'stray XKM')
        return dict(args=args,server=server.pid,client=client.pid,uid=uid,server_rc=rc,
                    client_rc=client.returncode,ready=ready.read_text().strip())
    finally:
        AUTH.unlink(missing_ok=True)
        if getattr(b,'desktop11',False):
            candidate=HOME/'mismatch.xkm'
            if candidate.is_file() and not candidate.is_symlink():
                shutil.copyfile(candidate,out('mismatch.xkm'))
                candidate.unlink()
        for name in ('Xorg.log','compiler.log','generated.xkm'):
            p=HOME/name
            if p.is_file() and not p.is_symlink():
                shutil.copyfile(p,out(name))


def run(b,modules):
    ev=b.evidence
    env=dict(PATH='/usr/bin:/usr/sbin',LC_ALL='C',HOME=str(HOME),XAUTHORITY=str(AUTH),
             LIBGL_ALWAYS_SOFTWARE='1',GALLIUM_DRIVER='softpipe',
             GBM_BACKENDS_PATH=str(M/'lib/gbm'),LIBGL_DRIVERS_PATH=str(M/'lib/dri'),
             LIBVA_DRIVERS_PATH=str(M/'lib/dri'))
    b.env=env.copy()
    absent()
    HOME.mkdir(mode=0o700)
    (M/'conf.d').mkdir()
    (M/SESSION_FILES[1]).write_text('# All virtual devices are defined in virtual.conf.\n')
    (M/'var/xkb').mkdir(mode=0o700,parents=True)
    shutil.copyfile(HERE/'virtual.conf',M/'virtual.conf')
    compiler=M/'bin/xkbcomp'
    full10.series(compiler,KEYS,ev,'moved',env)
    data=dict(env=env,abi=modules,full=full10.pair(ev),runs=[],old_absent=True,
              mate={k:shutil.which(k,path=env['PATH']) for k in ('mate-session','marco','mate-panel','caja')})
    compiler.rename(M/'bin/xkbcomp.real')
    guard=HERE/'xkm-guard.sh'
    if getattr(b,'desktop11',False):guard=HERE.parent/'run011/xkm11.sh'
    shutil.copyfile(guard,compiler)
    compiler.chmod(0o700)
    check_tree(M)
    p=KEYS/'rules/evdev'
    off=M/'disabled-evdev'
    p.rename(off)
    try:
        try: check_tree(M)
        except ValueError as exc: data['diagnostic']=str(exc)
        else: raise ValueError('missing rules accepted')
    finally:
        off.rename(p)
    check_tree(M)
    # Test the DDX separately with no alternate search directory.
    driver=M/'lib/xorg/modules/drivers/dummy_drv.so'
    driver.rename(off)
    try:
        try: check_tree(M)
        except ValueError as exc: data['missing_ddx']=str(exc)
        else: raise ValueError('missing dummy accepted')
    finally:
        off.rename(driver)
    check_tree(M)
    data['files']={k:full10.sha(M/k) for k in [*RUNTIME,*EXTRA,*SESSION_FILES]}
    for rel in EXTRA[:3]:
        b.run(M,'ldd',M/rel)
    for target in ('lib/xorg/modules/extensions/libglx.so','bin/Xorg'):
        b.run(M,'pvs','-r','-s',M/target)
    # Preserve private server symbol offsets even on a failed connection.
    with (ev/'r10-symbols.log').open('wb') as stream:
        sp.run(['/usr/gnu/bin/nm','-an',M/'bin/Xorg'],stdout=stream,
               stderr=sp.STDOUT,env=env,timeout=30,check=True)
    # Inspect the actual VM libc, not just symbol needs on the imported module.
    raw=b.capture('/usr/gnu/bin/nm','-D','--defined-only','/lib/amd64/libc.so.1')
    data['libc']=[s for s in raw.splitlines() if re.search(r'\b(__assert_c99|reallocarray)@',s)]
    creds={}
    uid=os.getuid()
    mode=stat.S_IMODE(ROOT.parent.stat().st_mode)
    original=stat.S_IMODE(ROOT.stat().st_mode)
    if uid==0:
        # Standard socket directories on a fresh VM can be absent. Create only
        # missing parents. Never unlink or chmod another display's files.
        for parent in {p.parent for p in SOCKETS[1:]}:
            if not os.path.lexists(parent):
                parent.mkdir(mode=0o700)
                parent.chmod(0o1777)
            require(parent.is_dir() and not parent.is_symlink() and parent.stat().st_uid==0,
                    'socket directory '+str(parent))
        u=pwd.getpwnam('nobody')
        uid=u.pw_uid
        creds=dict(user=uid,group=u.pw_gid,extra_groups=[])
        for p in (M,*M.rglob('*')):
            if not p.is_symlink():
                p.chmod(0o755 if p.is_dir() or p.parent==M/'bin' else 0o644)
        for p in (HOME,M/'var/xkb'):
            os.chown(p,uid,u.pw_gid)
            p.chmod(0o700)
        ROOT.chmod(0o711)
        ROOT.parent.chmod(0o711)
    require(uid!=0,'privileged session')
    try:
        for index in (1,2):
            data['runs'].append(one(b,index,creds,env,uid))
    finally:
        ROOT.chmod(original)
        ROOT.parent.chmod(mode)
        data['hashes']={p.name:full10.sha(p) for p in ev.glob('r10-[12]-*')}
        (ev/'r10-session.json').write_text(json.dumps(data,indent=2)+'\n')
