"""Offline, single-writer install. Operate on a stopped configuration, never a live driver."""
import datetime
import fcntl
import grp
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tempfile

BASE = 'var/backups/chuwi-touchpad'
LAST = BASE + '/LAST-INSTALL-BACKUP'
FDI = 'etc/hal/fdi/preprobe/10osvendor/09-chuwipad.fdi'
MODULES = ['kernel/drv/amd64/' + m for m in ['i2cnex','intel_lpss_i2c','tp_iichid']]
CONF = 'kernel/drv/intel_lpss_i2c.conf'
RULES = {
 'etc/devlink.tab': 'type=ddi_mouse;name=XXXX0000;minor=chuwipad\tchuwipad',
 'etc/logindevperm': '/dev/vt/console_user\t0600\t/dev/chuwipad',
 'etc/minor_perm': 'tp_iichid:chuwipad 0600 root sys',
}
ALIASES = {'intel_lpss_i2c':['pci8086,54eb'], 'tp_iichid':['XXXX0000','PNP0C50']}
OLD = ['driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config '+x+' -'
       for x in ('post-attach','pre-detach')]
REG = ['etc/name_to_major','etc/rem_name_to_major','etc/driver_aliases']
FILES = MODULES + [CONF,FDI,'etc/dacf.conf'] + list(RULES) + REG + ['reconfigure',LAST]
HERE = Path(__file__).resolve().parent

def require(test, detail):
    if not test:
        raise RuntimeError(detail)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read(path):
    if path.is_symlink():
        raise RuntimeError('unexpected link ' + str(path))
    if not path.exists():
        return None
    st = path.stat()
    require(stat.S_ISREG(st.st_mode), str(path))
    return [digest(path.read_bytes()), stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid]

def atomic(path, data, attrs):
    fd, name = tempfile.mkstemp(dir=str(path.parent),prefix='.chuwi-')
    try:
        with os.fdopen(fd,'wb') as out:
            out.write(data)
            out.flush()
            os.fchown(fd, attrs[1], attrs[2])
            os.fchmod(fd, attrs[0])
            os.fsync(fd)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def register(driver, aliases):
    subprocess.run(['/usr/sbin/add_drv','-n','-i',' '.join('"'+x+'"' for x in aliases),
                    driver],check=True)

def line_words(path):
    for line in path.read_text().splitlines():
        words = line.partition('#')[0].split()
        if words:
            yield [w.strip('"') for w in words]

class Transaction:
    def __init__(self, root, pkg, owner, add_driver, step=lambda label: None):
        self.root, self.pkg, self.owner = root, pkg, owner
        self.add_driver, self.step = add_driver, step
        self.base = root/BASE
        self.marker = root/LAST

    def snapshot(self):
        return {key:read(self.root/key) for key in FILES}

    def restore(self, backup, before):
        require(set(before)==set(FILES),'incomplete inventory')
        for k,attrs in before.items():
            if attrs:
                require(read(backup/k)==attrs, 'invalid backup '+k)
        failures=[]
        for k in list(reversed(FILES[:-1])) + [LAST]:
            path = self.root/k
            try:
                if read(path)==before[k]:
                    continue
                if before[k]:
                    atomic(path,(backup/k).read_bytes(),before[k][1:])
                else:
                    path.unlink()
            except Exception as exc:
                failures.append((k,str(exc)))
        require(not failures and self.snapshot()==before,'restore failed '+str(failures))

    def rollback(self, backup):
        require(backup.parent==self.base and not backup.is_symlink() and
                backup.stat().st_uid==self.owner[0] and
                stat.S_IMODE(backup.stat().st_mode)==0o700, 'invalid backup')
        before=json.loads((backup/'before.json').read_text())
        after=json.loads((backup/'after.json').read_text())
        now=self.snapshot()
        if now==before:
            return
        require(self.marker.read_text().strip()==str(backup),'rollback must be LIFO')
        for k in FILES:
            if k=='reconfigure' and now[k] is None:
                continue
            require(now[k]==after[k], 'post-install edit, refusing overwrite '+k)
        self.restore(backup,before)

    def bindings(self):
        rows=list(line_words(self.root/REG[0]))
        aliases=list(line_words(self.root/REG[2]))
        missing=[]
        for name,ids in ALIASES.items():
            registered=[r for r in rows if r[0]==name]
            require(len(registered)<=1,'duplicate binding '+name)
            for alias in ids:
                owners=[r[0] for r in aliases if alias in r[1:]]
                require(owners==([name] if registered else []),'ambiguous alias '+alias)
            if not registered:
                missing.append(name)
        return missing

    def install(self):
        before=self.snapshot()
        missing=self.bindings()
        targets={k:((self.pkg/k).read_bytes(),[0o755,*self.owner]) for k in MODULES}
        for k,src in [(CONF,CONF),(FDI,'chuwipad.fdi')]:
            targets[k]=((self.pkg/src).read_bytes(),[0o644,*self.owner])
        for k,rule in RULES.items():
            path=self.root/k
            raw=path.read_bytes() if before[k] else b''
            if k=='etc/logindevperm':
                require(any(r[:2]==['/dev/vt/console_user','0600'] and len(r)>2 and
                            '/dev/mouse' in r[2].split(':') for r in line_words(path)),
                        'unrecognized console ownership policy')
            lines=[l for l in raw.decode().splitlines() if 'chuwipad' in l.partition('#')[0]]
            require(not lines or lines==[rule],'conflicting rule '+k)
            if not lines:
                raw+= (b'\n' if raw and not raw.endswith(b'\n') else b'')+rule.encode()+b'\n'
            targets[k]=(raw,before[k][1:] if before[k] else [0o644,*self.owner])
        k='etc/dacf.conf'
        raw=(self.root/k).read_bytes()
        kept=[l for l in raw.splitlines(True) if l.strip().decode() not in OLD]
        require(not any(b'tp_iichid:' in l.partition(b'#')[0] for l in kept),
                'unrecognized DACF rule')
        targets[k]=(b''.join(kept),before[k][1:])
        if not missing and all(before[k]==[digest(data),*attrs] for k,(data,attrs) in targets.items()):
            print('ALREADY_INSTALLED')
            return
        tag=datetime.datetime.utcnow().strftime('%Y%m%dT%H%M%S.%fZ')
        backup=self.base/tag
        backup.mkdir(mode=0o700)
        for k,attrs in before.items():
            if attrs:
                f=backup/k
                f.parent.mkdir(parents=True,exist_ok=True)
                atomic(f,(self.root/k).read_bytes(),attrs[1:])
                require(read(f)==attrs,'incomplete backup '+k)
        (backup/'before.json').write_text(json.dumps(before,sort_keys=True))
        require(before==self.snapshot(),'configuration changed while backing up')
        print('BACKUP='+str(backup),flush=True)
        try:
            for k,(data,attrs) in targets.items():
                if before[k]!=[digest(data),*attrs]:
                    atomic(self.root/k,data,attrs)
                    self.step(k)
            for name in missing:
                self.step('before add '+name)
                self.add_driver(name,ALIASES[name])
                self.step('after add '+name)
            require(not self.bindings(),'unregistered driver')
            if not (self.root/'reconfigure').exists():
                atomic(self.root/'reconfigure',b'',[0o644,*self.owner])
                self.step('reconfigure')
            require(all(read(self.root/k)==[digest(data),*attrs] for k,(data,attrs) in targets.items()),
                    'readback mismatch')
            after=self.snapshot()
            marker=(str(backup)+'\n').encode()
            after[LAST]=[digest(marker),0o600,*self.owner]
            (backup/'after.json').write_text(json.dumps(after,sort_keys=True))
            self.step('before marker')
            atomic(self.marker,marker,after[LAST][1:])
            self.step('after marker')
            require(after==self.snapshot(),'commit readback')
        except BaseException:
            if self.root==Path('/'):
                for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):
                    signal.signal(sig,signal.SIG_IGN)
            self.restore(backup,before)
            print('INSTALL_ROLLBACK=PASS',file=sys.stderr)
            raise
        print('INSTALL=PASS')

def interrupted(number,frame):
    raise InterruptedError(number)

def main():
    os.umask(0o077)
    require(os.geteuid()==0,'root required')
    require(os.uname().sysname=='SunOS' and os.uname().version in
            ('illumos-c893fd03ad','illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67') and
            subprocess.check_output(['/usr/bin/isainfo','-k']).strip()==b'amd64','wrong kernel')
    subprocess.run(['/bin/sh',str(HERE/'verify-package.sh')],check=True)
    job=Transaction(Path('/'),HERE,(0,grp.getgrnam('sys').gr_gid),register)
    for k in FILES:
        require((job.root/k).parent.resolve()==(job.root/k).parent, 'indirect directory '+k)
    job.base.mkdir(parents=True,exist_ok=True,mode=0o700)
    require(job.base.stat().st_uid==0 and not job.base.stat().st_mode & 0o022,'unsafe backup directory')
    with (job.base/'.install.lock').open('a') as lock:
        fcntl.lockf(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):
            signal.signal(sig,interrupted)
        if sys.argv[1:]==['install']:
            job.install()
        elif sys.argv[1:]==['uninstall'] or (len(sys.argv)==3 and sys.argv[1]=='rollback'):
            b=Path(sys.argv[2] if len(sys.argv)==3 else job.marker.read_text().strip())
            job.rollback(b)
            print('RESTORED='+str(b))
        else:
            raise SystemExit('install | rollback BACKUP | uninstall')
if __name__=='__main__':
    main()
