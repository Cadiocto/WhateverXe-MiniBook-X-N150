"""Non-root replay against authentic reference packages, never the live OS."""
import hashlib,sys,tempfile,os,subprocess,shutil,importlib.util,contextlib,types
from unittest.mock import patch
from pathlib import Path
src,diag,old,new,package=map(lambda p:Path(p).resolve(),sys.argv[1:])
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod
assert os.getuid()!=0
x=load(new/'setup.py','run216setup')
u=load(package/'update.py','tray143update')
def reject(name,fn):
    try:
        fn()
    except (OSError,ValueError,RuntimeError) as exc:
        print(name,'rejected',type(exc).__name__)
    else:
        raise AssertionError(name)
def platform(meta=b'1-1-6-2437',smf=b'online',arch=b'amd64'):
    def cmd(args,**kw):
        return dict(isainfo=arch,dladm=meta,profiles=b'user :AX101 Wi-Fi Control',svcs=smf,python3=b'')[Path(args[0]).name]
    with patch.object(u.os,'uname',return_value=types.SimpleNamespace(version='illumos-c893fd03ad')),patch.object(u.subprocess,'check_output',side_effect=cmd):
        with patch.object(Path,'read_text',return_value='AX101 Wi-Fi Control:suser:cmd:::/usr/local/libexec/ax101-wifi-priv:uid=0'):
            u.platform(types.SimpleNamespace(pw_name='user'))
platform()
reject('bad ABI',lambda:platform(b'0-1-2-3'))
reject('SMF',lambda:platform(smf=b'disabled'))
reject('architecture',lambda:platform(arch=b'i386'))
def scenario(td,d1):
    root=Path(td)/'oi';home=root/'export/home/user'
    home.mkdir(parents=True)
    env=dict(os.environ,HOME=str(home),PATH=str(root)+':/usr/bin:/bin',PYTHONDONTWRITEBYTECODE='1')
    (root/'pfexec').write_text('#!/bin/sh\nexit 99\n')
    (root/'pfexec').chmod(0o700)
    def run(*cmd):
        subprocess.run(cmd,env=env,stdout=subprocess.DEVNULL,check=True)
    run('/bin/sh',str(src/'install.sh'))
    raw=(home/x.AUTO).read_bytes()
    if d1:
        run('/usr/bin/python3',diag/'ax101-diag.py','install')
        assert (home/x.AUTO).read_bytes()!=raw
    for name in (x.MOD,x.FW,x.HELP):
        dst=root/name
        dst.parent.mkdir(exist_ok=True,parents=True)
        dst.write_bytes((src/'ax101-wifi-priv' if name==x.HELP else old/'payload'/dst.name).read_bytes())
        dst.chmod(0o555 if name==x.HELP else 0o644)
    for name in ('etc/security/exec_attr','etc/security/prof_attr','etc/user_attr','etc/driver_aliases','etc/name_to_major',
                 'export/home/user/.config/ax101-wifi/profiles/fixture.json','export/home/user/.local/share/ax101-diagnostics/sessions/kept'):
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(os.urandom(99));p.chmod(0o600)
    desk=home/('Рабочий стол' if d1 else 'Desktop')
    desk.mkdir()
    if d1:
        (home/'.config/user-dirs.dirs').write_text('XDG_DESKTOP_DIR="$HOME/Рабочий стол"\n')
        icon=desk/'old-name.desktop'
        icon.write_bytes(raw);icon.chmod(0o744)
    else:
        icon=desk/'AX101-WiFi.desktop'
    (desk/'unrelated.desktop').write_text('Exec=/usr/bin/true\n')
    for f in ['.config/ax101-wifi/run216/last','.config/ax101-wifi/run216/manual-off','.config/ax101-wifi/run216/example.json',
              '.local/share/ax101-216/events','.local/share/ax101-216/tray.lock']:
        p=home/f;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        p.write_bytes(b'1' if f.endswith('-off') else os.urandom(109));p.chmod(0o600)
    def snap():
        return {str(p):x.capture(p) for p in root.rglob('*') if p.is_file() and root/x.DB not in p.parents and root/u.DB not in p.parents}
    initial=snap()
    tx=x.Upgrade(root,home,new)
    tx.install()
    baseline=snap()
    parent=x.capture(tx.marker),tx.snapshot.read_bytes()
    a=u.Upgrade(root,home,package)
    def same_parent():
        assert parent==(x.capture(tx.marker),tx.snapshot.read_bytes())
        for k,h in u.PIN.items():
            assert x.capture(root/k)[0]==h
    def nested():
        with u.hold(None,home):
            pass
    with u.hold(None,home):
        reject('active Tray lock',nested)
    nested()
    conflict=desk/'Unknown-AX101.desktop'
    conflict.write_text('[Desktop Entry]\nExec=/unrelated\n')
    reject('unknown launcher',a.install)
    conflict.unlink()
    more=home/'.config/autostart/other.desktop'
    more.write_text('Exec=/usr/local/lib/ax101/tray\n')
    reject('duplicate startup',a.install)
    more.unlink()
    link=root/u.LIB/'manager.py'
    link.symlink_to(root/u.MOD)
    reject('symlink',a.install);link.unlink()
    touched=root/u.LIB/'tray.py'
    mode=touched.stat().st_mode
    touched.chmod(0o666)
    reject('permissions',a.install)
    touched.chmod(mode)
    copy=Path(td)/'corrupt'
    shutil.copytree(package,copy)
    (copy/'app/axio.py').write_bytes(b'x')
    reject('damaged ZIP payload',u.Upgrade(root,home,copy).install)
    with patch.object(u.shutil,'disk_usage',return_value=types.SimpleNamespace(free=0)):
        reject('space',a.install)
    assert baseline==snap()
    for stop in (5,11):
        replace=u.replace
        count=0
        def fail(p,e):
            nonlocal count
            count+=1
            if count==stop:
                raise OSError('injected')
            return replace(p,e)
        with patch.object(u,'replace',side_effect=fail):
            reject('mid-transaction fault '+str(stop),a.install)
        assert baseline==snap() and a.status()=='restored'
    pid=os.fork()
    if not pid:
        try:
            def crash(p,e):
                replace(p,e)
                if p==icon:
                    os._exit(42)
            u.replace=crash
            a.install()
        finally:
            os._exit(43)
    assert os.waitpid(pid,0)[1]==42*256 and a.status()=='installing'
    reject('crash requires recovery',a.install)
    a.rollback()
    assert baseline==snap()
    a.install();a.install()
    assert icon.stat().st_mode&0o111 and icon.read_bytes()==(package/'show.desktop').read_bytes()
    assert (home/u.AUTO).read_bytes()==(package/'startup.desktop').read_bytes()
    assert len(list((home/u.AUTO).parent.glob('*.desktop')))==1
    same_parent()
    for name in (new/'app').iterdir():
        if name.name in ('ax101-report','ax101-wifi-priv','ax101.xml'):continue
        real=root/u.LIB/name.name
        assert real.read_bytes()==((package/'app'/name.name) if name.name in u.FILES else name).read_bytes()
    for name in u.FILES:
        assert (root/u.LIB/name).read_bytes()==(package/'app'/name).read_bytes()
    changed={k for k,v in snap().items() if v!=baseline.get(k)}
    allowed={str(root/u.LIB/n) for n in u.FILES}|{str(icon),str(home/u.AUTO)}
    assert changed==allowed,(changed-allowed,allowed-changed)
    start=snap()
    icon.write_text('modified by owner')
    reject('drift on reinstall',a.install)
    reject('drift on rollback',a.rollback)
    icon.write_bytes((package/'show.desktop').read_bytes())
    assert start==snap()
    (home/u.AUTO).write_bytes((package/'disabled.desktop').read_bytes())
    a.install()
    a.rollback(True)
    assert snap()[str(root/u.LIB/'tray.py')]==start[str(root/u.LIB/'tray.py')]
    assert x.capture(home/u.AUTO)==baseline[str(home/u.AUTO)]
    assert x.capture(icon)==baseline.get(str(icon))
    a.rollback();a.rollback()
    assert snap()==baseline
    same_parent()
    a.install()
    a.rollback()
    assert snap()==baseline
    same_parent()
    tx.rollback()
    assert initial==snap()
    if d1:
        run('/usr/bin/python3',home/'.local/share/ax101-diagnostics/ax101-diag.py','restore')
        assert (home/x.AUTO).read_bytes()==raw
    print('UPD-01..04 PASS D1=%s 215=%d RC3=%d changed=%d modes uid gid bytes and RC3 parent transaction exact'%(d1,len(initial),len(baseline),len(changed)))
    print('RUN215',x.OLD[x.MOD],'RC3 and 143',u.PIN[u.MOD],'FW',u.PIN[u.FW])
for d1 in (False,True):
    with tempfile.TemporaryDirectory() as td:
        scenario(td,d1)
