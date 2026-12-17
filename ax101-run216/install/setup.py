#!/usr/bin/python3 -I
"""Transaction for an existing, registered RUN215. Never load a live module."""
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
import time

BASE=Path(__file__).resolve().parent
MOD='kernel/drv/amd64/iwx'
FW='kernel/firmware/iwx/iwx-so-a0-hr-b0-77'
HELP='usr/local/libexec/ax101-wifi-priv'
MAN='lib/svc/manifest/site/ax101.xml'
SRV='svc:/site/ax101:default'
OLD={MOD:'d665dd3b79c56c8c9dd45455090436410aa6cf1701ca9b5717cc3fe21b1d1998',
     FW:'bed4958236366c3c451b3ec994a56b2ad83c08d70e0a1eae42fb00f2eaabbcc8',
     HELP:'56bc2e6c9e29be36413c0577c32e7cfccde60d8483399953930d206b81a1fe4c'}
APP='.local/bin/ax101-wifi-tray.py'
AUTO='.config/autostart/ax101-wifi-tray.desktop'
OLDAPP='ba9c219fb655b1a977918b388e7d2103a2a26ba40ef53eb053e822e8c51a5293'
LIB='usr/local/lib/ax101'
DB='var/opt/ax101-run216'
LOG='var/opt/ax101'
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

def verify(base):
    entries={}
    for line in (base/'SHA256SUMS').read_text().splitlines():
        h,n=line.split('  ',1)
        check(n not in entries and not n.startswith('/') and '..' not in Path(n).parts,'invalid manifest')
        f=base/n
        check(not f.is_symlink() and f.is_file() and sha(f.read_bytes())==h,'checksum '+n)
        entries[n]=h
    check(set(entries)=={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file() and p!=base/'SHA256SUMS'},'file set')
    check((base/'iwx').read_bytes()[:6]==b'\x7fELF\x02\x01' and entries['iwx'] not in
          (OLD[MOD],'d0477e0f8f7781ed5f5e6aa341d43b2c188cea5f688128d7eefbfb0a2dc47933'),'invalid module')
    check(entries['iwx-so-a0-hr-b0-77']==OLD[FW],'firmware')
    return entries

def command(*args,optional=False):
    p=subprocess.run(args,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    if not optional:
        check(p.returncode==0,' '.join(args[:2])+' rc='+str(p.returncode))
    return p

def pci_match(text):
    # illumos prtconf -v. Only accept all four numeric properties from
    # one hardware group. No driver bind or live interface is needed.
    wanted={'vendor-id':0x8086,'device-id':0x54f0,
            'subsystem-vendor-id':0x8086,'subsystem-id':0x0244}
    count=0
    lines=text.expandtabs().splitlines()
    for i,header in enumerate(lines):
        if header.strip()!='Hardware properties:':
            continue
        indent=len(header)-len(header.lstrip())
        values={}
        for k in range(i+1,len(lines)):
            line=lines[k]
            if not line.strip():
                continue
            if len(line)-len(line.lstrip())<=indent:
                break
            name=re.fullmatch(r"name='([a-z-]+)' type=int items=1",line.strip())
            if not name or name[1] not in wanted:
                continue
            if k+1==len(lines) or name[1] in values:
                break
            value=re.fullmatch(r'value=([0-9a-fA-F]{8})',lines[k+1].strip())
            if not value:
                break
            values[name[1]]=int(value[1],16)
        else:
            k=len(lines)
        if values==wanted:
            count+=1
    return count==1

def platform_checks():
    check(command('/usr/bin/isainfo','-k').stdout.strip()==b'amd64','kernel architecture')
    check(pci_match(command('/usr/sbin/prtconf','-v').stdout.decode(errors='replace')),
          'expected a single 8086:54f0 / 8086:0244 PCI device')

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
            except Exception:
                os._exit(1)
        check(os.waitpid(pid,0)[1]==0,'user desktop or permissions')
        f.seek(0)
        return json.load(f)

class Upgrade:
    def __init__(self,root,home,base,user=None,live=False):
        self.root,self.home,self.base,self.user,self.live=root,home,base,user,live
        self.db=root/DB
        self.manifest=root/MAN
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

    def service(self,enable):
        if not self.live:
            return
        if enable:
            command('/usr/sbin/svccfg','import',str(self.manifest))
            command('/usr/sbin/svcadm','enable','-s',SRV)
            check(command('/usr/bin/svcs','-H','-o','state',SRV).stdout.strip()==b'online','service not online')
        elif command('/usr/bin/svcs','-H',SRV,optional=True).returncode==0:
            command('/usr/sbin/svcadm','disable','-s',SRV)
            command('/usr/sbin/svccfg','delete','site/ax101')

    def validate(self,tx,partial):
        check(tx['home']==str(self.home),'other user')
        for k,before in tx['before'].items():
            after=tx['after'][k]
            for e in (before,after):
                if e is not None:
                    raw(e)
            current=self.file(k)
            check(current==after or (partial and current==before),'subsequent change '+k)

    def restore_home(self,mount):
        # Recovery from a different BE. No system files, markers or SMF.
        check(mount.is_absolute() and mount!=Path('/'),'mount original BE first')
        source=mount/DB/'transaction.json'
        if self.live:
            secure(source.parent)
        with os.fdopen(os.open(source,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
            st=os.fstat(f.fileno())
            check(stat.S_ISREG(st.st_mode) and st.st_uid==self.uid and
                  not st.st_mode&0o077 and st.st_nlink==1 and st.st_size<12582912,
                  'unsafe backup')
            tx=json.load(f)
        check(tx['home']==str(self.home),'other user')
        keys=['@'+APP,'@'+AUTO]
        owner=self.user.pw_uid if self.user else self.uid
        for key in keys:
            old=tx['before'][key]
            check(old[2]==owner and not old[1]&0o7022,'unsafe desktop mode')
            raw(old)
            raw(tx['after'][key])
            check(self.file(key) in (old,tx['after'][key]),'subsequent change '+key)
        check(tx['before']['@'+APP][0]==OLDAPP,'wrong baseline')
        for key in keys:
            if self.file(key)!=tx['before'][key]:
                self.file(key,tx['before'][key],tx['after'][key])
        print('HOME_RESTORED=RUN215')

    def rollback(self):
        state=self.status()
        check(state in ('installing','rolling-back','installed'),'no active RUN216')
        tx=json.loads(self.snapshot.read_text())
        self.validate(tx,state!='installed')
        self.mark('rolling-back')
        self.service(False)
        for k,before in reversed(list(tx['before'].items())):
            if self.file(k)!=before:
                self.file(k,before,tx['after'][k])
        for p in reversed(tx['dirs']):
            try:
                (self.root/p).rmdir()
            except OSError:
                pass # retain diagnostic history and any subsequent files
        self.mark('restored')
        print('RESTORED=RUN215')

    def install(self):
        verify(self.base)
        if self.status()=='installed':
            tx=json.loads(self.snapshot.read_text())
            self.validate(tx,False)
            check(tx['package']==sha((self.base/'SHA256SUMS').read_bytes()),'rollback first')
            print('ALREADY_INSTALLED')
            return
        check(self.status() in ('empty','restored'),'unfinished transaction, rollback first')
        if self.live:
            check(os.uname().version=='illumos-c893fd03ad','kernel mismatch')
            platform_checks()
            check(re.search('(?m)^iwx\\s+[0-9]+$',(self.root/'etc/name_to_major').read_text()),'driver registration')
            check(any(re.match(r'^iwx\s',x) and 'pci8086,54f0' in x for x in (self.root/'etc/driver_aliases').read_text().splitlines()),'driver alias')
            check('AX101 Wi-Fi Control:suser:cmd:::/usr/local/libexec/ax101-wifi-priv:uid=0' in (self.root/'etc/security/exec_attr').read_text().splitlines(),'RUN215 RBAC')
            check('AX101 Wi-Fi Control' in command('/usr/bin/profiles',self.user.pw_name).stdout.decode(),'profile absent')
            command('/usr/sbin/svccfg','validate',str(self.base/'app/ax101.xml'))
            check(command('/usr/bin/svcs','-H',SRV,optional=True).returncode!=0,'service exists')
        content={MOD:'iwx',HELP:'app/ax101-wifi-priv','usr/bin/ax101-report':'app/ax101-report',MAN:'app/ax101.xml'}
        for name in ('axio.py','controller.py','telemetry.py','storage.py','priv.py','tray.py','monitor','tray'):
            content[LIB+'/'+name]='app/'+name
        before={k:self.file(k) for k in list(content)+[FW,'@'+AUTO,'@'+APP]}
        for k,h in OLD.items():
            check(before[k] and before[k][0]==h and before[k][2]==self.uid and not before[k][1]&0o022,'unexpected RUN215 '+k)
        for k in set(content)-set(OLD):
            check(before[k] is None,'conflict '+k)
        app=before['@'+APP]
        desktop=before['@'+AUTO]
        owner=self.user.pw_uid if self.user else self.uid
        check(app and app[0]==OLDAPP and app[2]==owner and desktop and desktop[2]==owner,'unexpected user files')
        data=raw(desktop).decode()
        execs=[x for x in data.splitlines() if x.startswith('Exec=')]
        check(len(execs)==1,'ambiguous desktop')
        if execs[0]!='Exec='+str(self.home/APP):
            d1=self.file('@.local/share/ax101-diagnostics/autostart.diagnostic')
            check(d1 and d1[0]==desktop[0] and execs[0].endswith('/ax101-diag.py launch'),'unknown D1 config')
        after=dict(before)
        for k,path in content.items():
            mode=0o444 if k==MAN or k.endswith('.py') else 0o555
            attrs=before[k][1:4] if before[k] else (mode,self.uid,self.gid)
            after[k]=item((self.base/path).read_bytes(),*attrs)
        data=data.replace(execs[0],'Exec=/usr/local/lib/ax101/tray')
        after['@'+AUTO]=item(data.encode(),*desktop[1:4])
        after['@'+APP]=item(b'#!/bin/sh\nexec /usr/local/lib/ax101/tray\n',0o755,app[2],app[3])
        self.db.mkdir(mode=0o700,parents=True,exist_ok=True)
        dirs=[]
        for k in list(content)+[LOG+'/events']:
            path=(self.root/k).parent
            for d in reversed([path]+list(path.parents)):
                if d!=self.root and self.root in d.parents and not d.exists() and str(d.relative_to(self.root)) not in dirs:
                    dirs.append(str(d.relative_to(self.root)))
        if self.live:
            secure(self.root/LOG)
        tx=dict(home=str(self.home),before=before,after=after,dirs=dirs,package=sha((self.base/'SHA256SUMS').read_bytes()))
        replace(self.snapshot,item(json.dumps(tx).encode(),0o600,self.uid,self.gid))
        check(json.loads(self.snapshot.read_text())==tx,'backup readback')
        self.mark('installing')
        try:
            for d in dirs:
                (self.root/d).mkdir(mode=0o755)
                (self.root/d).chmod(0o755)
            for k,e in after.items():
                if before[k]!=e:
                    self.file(k,e,before[k])
            self.service(True)
            self.validate(tx,False)
            self.mark('installed')
        except BaseException:
            self.rollback()
            raise
        print('BACKUP='+str(self.snapshot))
        print('INSTALL=PASS')

def main():
    os.umask(0o077)
    emergency=len(sys.argv)==4 and sys.argv[1]=='restore-home'
    check(os.getuid()==0 and (emergency or
          (len(sys.argv)==3 and sys.argv[1] in ('install','rollback'))),
          'setup.py install|rollback USER or restore-home USER MOUNT')
    user=pwd.getpwnam(sys.argv[2])
    check(user.pw_uid!=0 and user.pw_dir.startswith('/'),'desktop user')
    secure(Path('/')/DB)
    fd=os.open('/var/run/ax101-update.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    tx=Upgrade(Path('/'),Path(user.pw_dir),BASE,user,True)
    if emergency:
        tx.restore_home(Path(sys.argv[3]))
    else:
        getattr(tx,sys.argv[1])()
if __name__=='__main__':
    main()
