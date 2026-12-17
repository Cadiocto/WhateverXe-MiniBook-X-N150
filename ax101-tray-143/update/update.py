#!/usr/bin/python3 -I
"""AX101 Tray 1.4.3. Reuse the RC3 file/uid primitives, never replace the parent transaction."""
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys
import tempfile
import contextlib
import shutil
BASE=Path(__file__).resolve().parent
MOD='kernel/drv/amd64/iwx'
FW='kernel/firmware/iwx/iwx-so-a0-hr-b0-77'
PIN={MOD:'c9b93146bcd2bfc5810ad66b55a0bc6d8cd87cddfcc63ce4c1e271fb08c14909',
     FW:'bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8'}
APP='.local/bin/ax101-wifi-tray.py'
AUTO='.config/autostart/ax101-wifi-tray.desktop'
LIB='usr/local/lib/ax101'
DB='var/opt/ax101-tray-143'
RC3='var/opt/ax101-run216'
PARENT='cf759961bb20cb722f2f0336d360e7cb7593be1748687487400e5e82f1cecaea'
FILES='desktop.py manager.py widgets.py axio.py controller.py priv.py telemetry.py tray.py tray'.split()
ENV=dict(LC_ALL='C',PATH='/usr/sbin:/usr/bin:/sbin:/bin',HOME='/')
def check(ok,why):
    if not ok:
        raise RuntimeError(why)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def secure(path):
    if path.resolve()!=path.absolute():
        raise ValueError('link in system path')
    for p in (path,)+tuple(path.parents):
        if p.exists():
            st=p.lstat()
            check(st.st_uid==0 and not st.st_mode&0o022 and stat.S_ISDIR(st.st_mode),'unsafe system directory '+str(p))

def capture(p):
    try:
        fd=os.open(str(p),os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(fd)
        check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<4194304,'unsafe input')
        data=f.read(4194304)
        return [sha(data),stat.S_IMODE(st.st_mode),st.st_uid,st.st_gid,base64.b64encode(data).decode()]

def item(data,mode,uid,gid):
    return [sha(data),mode,uid,gid,base64.b64encode(data).decode()]
def raw(entry):
    b=base64.b64decode(entry[4],validate=True)
    check(sha(b)==entry[0],'backup checksum')
    return b
def syncdir(path):
    fd=os.open(str(path),os.O_RDONLY)
    try:
        try:
            os.fsync(fd)
        except OSError as e:
            if e.errno!=22:
                raise
    finally:
        os.close(fd)
def replace(p,entry):
    if entry is None:
        p.unlink()
    else:
        fd,tmp=tempfile.mkstemp(dir=str(p.parent),prefix='.ax-')
        try:
            with os.fdopen(fd,'wb') as f:
                f.write(raw(entry))
                f.flush()
                if os.getuid()==0:
                    os.fchown(fd,entry[2],entry[3])
                os.fchmod(fd,entry[1])
                os.fsync(fd)
            os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    syncdir(p.parent)

class LauncherConflict(RuntimeError):
    def __init__(self):
        super().__init__('AX101: unknown desktop Exec or duplicate autostart. Check .desktop files. No launcher replaced.')

def as_user(user,fn):
    # No root writes through a user-owned path, including during rollback.
    if not user:
        return fn()
    with tempfile.TemporaryFile() as f:
        pid=os.fork()
        if not pid:
            try:
                os.setgroups([])
                os.setgid(user.pw_gid)
                os.setuid(user.pw_uid)
                os.chdir('/')
                f.write(json.dumps(fn()).encode())
                f.flush()
                os._exit(0)
            except LauncherConflict:
                # Pass a fixed code only. Never echo user-controlled Exec to root.
                os._exit(42)
            except Exception:
                os._exit(1)
        status=os.waitpid(pid,0)[1]
        if os.WIFEXITED(status) and os.WEXITSTATUS(status)==42:
            raise LauncherConflict()
        check(status==0,'user desktop or permissions')
        f.seek(0)
        return json.load(f)

class Upgrade:
    def __init__(self,root,home,base,user=None,live=False):
        self.root,self.home,self.base,self.user,self.live=root,home,base,user,live
        self.db=root/DB
        self.snapshot=self.db/'transaction.json'
        self.marker=self.db/'status'
        self.uid=os.getuid()
        self.gid=os.getgid()
    def mark(self,value):
        replace(self.marker,item(value.encode(),0o600,self.uid,self.gid))

    def status(self):
        return self.marker.read_text() if self.marker.exists() else 'empty'

    def file(self,key,entry=False,expected=False):
        def access():
            p=(self.home/key[1:] if key.startswith('@') else self.root/key)
            if key.startswith('@'):
                check(p.parent.resolve()==p.parent.absolute(), 'unsafe home')
            elif self.live:
                secure(p.parent)
            before=capture(p)
            if entry is not False:
                check(before==expected,'subsequent change '+key)
                replace(p,entry)
                check(capture(p)==entry,'write verification '+key)
            return before
        return as_user(self.user,access) if key.startswith('@') else access()

    def parent(self,install):
        parent=self.root/RC3
        if self.live:
            secure(parent)
        check((parent/'status').read_text()=='installed','RC3 not active')
        p=parent/'transaction.json'
        st=p.lstat()
        check(stat.S_ISREG(st.st_mode) and st.st_uid==self.uid and not st.st_mode&0o077
              and st.st_nlink==1 and st.st_size<16*1024**2,'unsafe RC3 transaction')
        data=p.read_bytes()
        original=json.loads(data)
        check(original['package']==PARENT and original['home']==str(self.home),'wrong RC3 or user')
        after=original['after']
        for k,h in PIN.items():
            check(after[k][0]==h and self.file(k)==after[k],'driver or firmware mismatch')
        check(b"V = '1.4.2'" in raw(after[LIB+'/axio.py']),'wrong tray')
        for k,entry in after.items():
            check('..' not in Path(k.lstrip('@')).parts and not k.lstrip('@').startswith('/'),'bad path')
            if not install and (k=='@'+AUTO or k in {LIB+'/'+f for f in FILES}):
                continue
            check(self.file(k)==entry,'RC3 drift '+k)
        return sha(data),after

    def check_package(self):
        base=self.base
        if self.live:
            secure(base)
            secure(base/'app')
        paths={'update.py','start.py','BUILD.txt','UPDATE-RU.md','show.desktop','startup.desktop','disabled.desktop'}
        paths.update('app/'+f for f in FILES)
        expected={}
        for p in base.rglob('*'):
            check(not p.is_symlink(),'symlink in package')
            if p==base/'app' and p.is_dir():
                continue
            st=p.lstat()
            check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==self.uid
                  and not st.st_mode&0o022 and st.st_size<1024**2,'unsafe file '+p.name)
            if p.name!='SHA256SUMS' or p.parent!=base:
                expected[p.relative_to(base).as_posix()]=sha(p.read_bytes())
        check(set(expected)==paths,'wrong package file set')
        exact=''.join(expected[k]+'  '+k+'\n' for k in sorted(paths)).encode()
        check(exact==(base/'SHA256SUMS').read_bytes(),'damaged manifest or payload')
        check(b"V = '1.4.3 RC2'" in (base/'app/axio.py').read_bytes(),'wrong release')
        info=(base/'BUILD.txt').read_text().splitlines()
        check('installer=TL13' in info and 'release=AX101-TL13' in info and
              'candidate=RC2' in info and 'tray=1.4.3' in info,'wrong installer')
        return sha(exact)

    def verify_tx(self):
        snap=capture(self.snapshot)
        check(snap and snap[1]==0o600 and snap[2]==self.uid,'backup access')
        tx=json.loads(raw(snap))
        check(tx['home']==str(self.home) and tx['parent']==self.parent(False)[0],'RC3 changed')
        d=tx['desktop']
        check(d.startswith('@') and not d.startswith('@/') and d.endswith('.desktop')
              and '..' not in Path(d[1:]).parts and d!='@'+AUTO,'invalid desktop key')
        paths={LIB+'/'+name for name in FILES}|{'@'+AUTO,d}
        for stage in ('before','after'):
            check(set(tx[stage])==paths,'bad transaction scope')
            for entry in tx[stage].values():
                if entry is not None:
                    raw(entry)
        raw(tx['disabled'])
        return tx

    def observe(self,tx,partial,home_only=False):
        result={}
        for key,entry in tx['after'].items():
            if home_only and not key.startswith('@'):
                continue
            now=self.file(key)
            check(now==entry or key=='@'+AUTO and now==tx['disabled'] or
                  partial and now==tx['before'][key],'subsequent change '+key)
            result[key]=now
        return result

    def rollback(self,home_only=False):
        if self.status()=='restored':
            print('ALREADY_RESTORED')
            return
        check(self.status() in ('installed','installing','rolling_back'),'no active tray backup')
        tx=self.verify_tx()
        current=self.observe(tx,True,home_only)
        if not home_only:
            self.mark('rolling_back')
        for k in reversed(list(current)):
            old=tx['before'][k]
            if current[k]!=old:
                self.file(k,old,current[k])
        for k in current:
            check(self.file(k)==tx['before'][k],'restore check '+k)
        if home_only:
            print('HOME_RESTORED=RC3')
            return
        self.parent(True)
        self.mark('restored')
        print('ROLLBACK=PASS TRAY=1.4.2')

    def install(self):
        package=self.check_package()
        if self.live:
            platform(self.user)
        if self.status()=='installed':
            tx=self.verify_tx()
            check(tx['package']==package,'different release, rollback first')
            self.observe(tx,False)
            print('ALREADY_INSTALLED')
            return
        check(self.status() in ('empty','restored'),'unfinished update, rollback first')
        parent,rc=self.parent(True)
        desktop='@'+as_user(self.user,lambda:find_desktop(self.home))
        keys=[LIB+'/'+f for f in FILES]+[desktop,'@'+AUTO]
        before={k:self.file(k) for k in keys}
        after={}
        uid=self.user.pw_uid if self.user else self.uid
        gid=self.user.pw_gid if self.user else self.gid
        for key,prior in before.items():
            if key!=desktop:
                check(prior==rc.get(key),'pre-existing file '+key)
            if key.startswith('@'):
                check(not prior or (prior[2]==uid and not prior[1]&0o7022 and
                                    (prior[3]==gid or not self.live)),'unsafe desktop metadata')
                startup=key=='@'+AUTO
                role='startup.desktop' if startup else 'show.desktop'
                attr=(prior[1] if startup else 0o755,uid,gid)
                after[key]=item((self.base/role).read_bytes(),*attr)
                if startup:
                    hidden=item((self.base/'disabled.desktop').read_bytes(),*attr)
            else:
                name=Path(key).name
                attrs=prior[1:4] if prior else (0o444,self.uid,self.gid)
                after[key]=item((self.base/'app'/name).read_bytes(),*attrs)
        if self.live:
            secure(self.db)
        self.db.mkdir(mode=0o700,parents=True,exist_ok=True)
        for folder in (self.db,self.root/LIB):
            check(shutil.disk_usage(folder).free>=8*1024**2,'need 8 MiB free')
        check(as_user(self.user,lambda:shutil.disk_usage(self.home).free>=1024**2),'need 1 MiB free in HOME')
        tx=dict(home=str(self.home),desktop=desktop,parent=parent,package=package,
                before=before,after=after,disabled=hidden)
        if self.live:
            tx['backup_be']=backup_be()
        replace(self.snapshot,item(json.dumps(tx).encode(),0o600,self.uid,self.gid))
        check(self.verify_tx()==tx,'backup readback')
        if self.live:
            print('BACKUP_VERIFIED='+str(self.snapshot),flush=True)
        self.mark('installing')
        try:
            for k,entry in after.items():
                self.file(k,entry,before[k])
            self.observe(tx,False)
            self.mark('installed')
        except BaseException:
            self.rollback()
            raise
        print('BACKUP='+str(self.snapshot))
        print('DESKTOP='+str(self.home/desktop[1:]))
        print('INSTALL=PASS TRAY=1.4.3-RC2 INSTALLER=TL13')

def find_desktop(home):
    check(home.resolve()==home and home.stat().st_uid==os.getuid(),'unsafe home')
    cfg=home/'.config/user-dirs.dirs'
    check(cfg.resolve()==cfg,'unsafe XDG path')
    path=None
    if cfg.exists():
        entry=capture(cfg)
        check(entry[2]==os.getuid() and not entry[1]&0o022,'unsafe XDG config')
        for line in raw(entry).decode().splitlines():
            if line.strip().startswith('XDG_DESKTOP_DIR='):
                match=re.fullmatch(r'XDG_DESKTOP_DIR="([^"\\`]+)"',line.strip())
                check(match and path is None,'unknown XDG desktop format')
                value=match[1]
                if value.startswith('$HOME/'):
                    value=str(home)+value[5:]
                check('$' not in value,'unexpected XDG variable')
                path=Path(value)
    if path is None:
        candidates=[p for p in (home/'Desktop',home/'Рабочий стол') if p.is_dir()]
        check(len(candidates)==1,'cannot identify desktop, check user-dirs.dirs')
        path=candidates[0]
    check(path.is_absolute() and home in path.parents and path.resolve()==path and path.is_dir()
          and path.stat().st_uid==os.getuid() and not path.stat().st_mode&0o022,'unsafe desktop')
    dest=path/'AX101-WiFi.desktop'
    found=[]
    exe='/'+LIB+'/tray'
    old=str(home/APP)
    allowed={exe,exe+' --show',old,'/usr/bin/python3 '+old,'python3 '+old,'"'+old+'"'}
    for folder in (path,(home/AUTO).parent):
        check(folder.resolve()==folder and folder.is_dir() and folder.stat().st_uid==os.getuid()
              and not folder.stat().st_mode&0o022,'unsafe launcher directory')
        for p in sorted(folder.glob('*.desktop')):
            if p==home/AUTO:
                continue
            named='ax101' in p.name.lower()
            if p.is_symlink() or not p.is_file():
                check(not named,'unsafe AX101 launcher')
                continue
            check(p.stat().st_size<256*1024,'oversize launcher')
            content=p.read_bytes().decode('utf-8','replace')
            lines=content.splitlines()
            cmds=[x[5:] for x in lines if x.startswith('Exec=')]
            if not (named or 'ax101' in content.lower() or any(c in allowed for c in cmds)):
                continue
            if not (folder==path and len(cmds)==1 and cmds[0] in allowed and
                    lines.count('[Desktop Entry]')==1 and 'Type=Application' in lines):
                raise LauncherConflict()
            found.append(p)
    check(len(found)<=1,'duplicate AX101 icons')
    return (found[0] if found else dest).relative_to(home).as_posix()

PROFILE='AX101 Wi-Fi Control'
ENDPOINT=PROFILE+':suser:cmd:::/usr/local/libexec/ax101-wifi-priv:uid=0'

def has_profile(output,username):
    # profiles(1) with a username prints a header, then one profile per
    # indented line. Also accept the exact inline form for the requested user.
    found=False
    for line in output.split('\n'):
        value=line.strip(' \t\r')
        if ':' in value:
            owner,value=value.split(':',1)
            if owner.strip(' \t')!=username:
                return False
            value=value.strip(' \t')
        if value==PROFILE:
            found=True
    return found

def platform(user):
    def run(*argv):
        try:
            return subprocess.check_output(argv,cwd='/',env=ENV,timeout=10,
                    stderr=subprocess.DEVNULL).decode().strip(' \r\n\t')
        except (OSError,subprocess.SubprocessError,UnicodeError) as exc:
            raise RuntimeError('platform check failed: '+argv[0]+' ('+type(exc).__name__+')') from None
    check(os.uname().version=='illumos-c893fd03ad','kernel mismatch')
    check(run('/usr/bin/isainfo','-k')=='amd64','kernel architecture')
    value=run('/usr/sbin/dladm','show-linkprop','-c','-o','VALUE','-p','_ax216_state','iwx0')
    m=re.fullmatch(r'([01])-([01])-([0-9]{1,3})-([0-9]{1,5})',value)
    check(m and int(m[2])<=int(m[1]) and int(m[3])<=255 and int(m[4])<=65535,'iwx0 ABI')
    profiles=run('/usr/bin/profiles',user.pw_name)
    check(has_profile(profiles,user.pw_name),'RBAC: missing AX101 Wi-Fi Control for '+user.pw_name)
    check(ENDPOINT in Path('/etc/security/exec_attr').read_text().split('\n'),'RBAC endpoint')
    check(run('/usr/bin/svcs','-H','-o','state','svc:/site/ax101:default')=='online','SMF offline or transitioning')
    run('/usr/bin/python3','-I','-B','-c',
        'import gi;gi.require_version("Gtk","3.0");'
        'from gi.repository import Gtk,GLib,Gdk,GdkPixbuf,Pango,Gio;'
        'p=GdkPixbuf.PixbufLoader.new_with_type("svg");'
        'p.write(b\'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4"/></svg>\');'
        'p.close();raise SystemExit(0 if p.get_pixbuf() is not None and '
        'any(f.get_name()=="svg" for f in GdkPixbuf.Pixbuf.get_formats()) else 1)')

def backup_be():
    # Keep the existing BE, never activate, destroy or overwrite one.
    name='ax101-pre-tl13-'+os.urandom(6).hex()
    print('BE_REQUEST='+name,flush=True)
    subprocess.run(['/usr/sbin/beadm','create',name],cwd='/',env=ENV,check=True)
    listing=subprocess.check_output(['/usr/sbin/beadm','list','-H',name],
                                   cwd='/',env=ENV,timeout=30).decode()
    rows=[line.split(';') for line in listing.splitlines() if line.strip()]
    check(len(rows)==1 and len(rows[0])>=7 and rows[0][0]==name and rows[0][2] in ('','-'),
          'cannot confirm inactive BE '+name)
    print('BACKUP_BE='+name,flush=True)
    return name


@contextlib.contextmanager
def hold(user,home):
    # The unprivileged child holds the same POSIX lock as either Tray
    # until commit / recovery or EOF on parent death.
    r,w=os.pipe()
    ack,send=os.pipe()
    pid=os.fork()
    if not pid:
        try:
            os.close(w)
            os.close(ack)
            if user:
                os.setgroups([])
                os.setgid(user.pw_gid)
                os.setuid(user.pw_uid)
                os.chdir('/')
            directory=home/'.local/share/ax101-216'
            check(directory.resolve()==directory,'unsafe tray directory')
            directory.mkdir(mode=0o700,parents=True,exist_ok=True)
            st=directory.stat()
            check(st.st_uid==os.getuid() and not st.st_mode&0o077,'unsafe tray directory')
            fd=os.open(str(directory/'tray.lock'),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
            st=os.fstat(fd)
            check(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and not st.st_mode&0o077
                  and st.st_nlink==1,'unsafe lock')
            fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            os.write(send,b'1')
            os.close(send)
            os.read(r,1)
            os._exit(0)
        except BaseException:
            os._exit(1)
    os.close(r)
    os.close(send)
    try:
        check(os.read(ack,1)==b'1','exit Tray first or check permissions')
        yield
    finally:
        os.close(ack)
        os.close(w)
        os.waitpid(pid,0)

def main():
    os.umask(0o077)
    rescue=len(sys.argv)==4 and sys.argv[1]=='restore-home'
    check(os.getuid()==0 and (rescue or len(sys.argv)==3 and sys.argv[1] in ('install','rollback')),
          'update.py install|rollback USER or restore-home USER MOUNT')
    user=pwd.getpwnam(sys.argv[2])
    home=Path(user.pw_dir)
    check(user.pw_uid!=0 and home.is_absolute(),'desktop user')
    root=Path(sys.argv[3]) if rescue else Path('/')
    check(root.is_absolute() and (not rescue or root!=Path('/') and os.path.ismount(root)),'mount required')
    secure(root/DB)
    fd=os.open('/var/run/ax101-update.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    tx=Upgrade(root,home,BASE,user,True)
    with hold(user,home):
        if rescue:
            tx.rollback(True)
        else:
            getattr(tx,sys.argv[1])()

if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print('STOP',str(exc),file=sys.stderr)
        sys.exit(1)
