"""RUN217. Enter only from the SHA-256-pinned, isolated Python command."""
import hashlib
import io
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import zipfile

NAME='AX101-RUN217-Installer'
APP='desktop.py manager.py widgets.py axio.py controller.py priv.py telemetry.py tray.py tray survey.py reach.py storage.py'
FILES={'start.py','update.py','BUILD.txt','UPDATE-RU.md','iwx'}
FILES.update('app/'+f for f in APP.split())

def require(ok,why):
    if not ok:
        raise RuntimeError(why)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def unpack(blob):
    payload={}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        prefix=NAME+'/'
        members=z.infolist()
        require(len(members)==len(FILES)+1,'member count')
        for f in members:
            key=f.filename[len(prefix):]
            require(key in FILES|{'SHA256SUMS'} and f.orig_filename==prefix+key and
                    key not in payload and f.external_attr>>16==0o100644 and
                    f.compress_type==zipfile.ZIP_DEFLATED and not f.flag_bits&1 and
                    0<f.file_size<1024**2,'unsafe ZIP member')
            payload[key]=z.read(f)
    sums=''.join(sha(payload[k])+'  '+k+'\n' for k in sorted(FILES)).encode()
    require(payload['SHA256SUMS']==sums,'manifest mismatch')
    return payload

def directory(p,private=True):
    s=p.lstat()
    require(stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and
            not s.st_mode & (0o7077 if private else 0o7022) and
            p.resolve()==p.absolute(),'unsafe directory '+str(p))

def readback(p,wanted):
    s=p.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid() and
            stat.S_IMODE(s.st_mode)==0o600 and s.st_size==len(wanted) and
            p.read_bytes()==wanted,'unexpected existing file '+str(p))

def save(p,b):
    with p.open('xb') as f:
        f.write(b)
        f.flush()
        os.fchmod(f.fileno(),0o600)
        os.fsync(f.fileno())
    readback(p,b)

def sync(p):
    fd=os.open(str(p),os.O_RDONLY)
    try:
        try:
            os.fsync(fd)
        except OSError as e:
            if e.errno!=22:
                raise
    finally:
        os.close(fd)

def verify(folder,blob,files):
    for d in (folder,folder/'pkg',folder/'pkg/app'):
        directory(d)
    require({x.name for x in folder.iterdir()}=={'pkg','AX101-RUN217-RC5-TL52-Installer.zip'},'unexpected staging files')
    readback(folder/('AX101-RUN217-RC5-TL52-Installer.zip'),blob)
    pkg=folder/'pkg'
    require({x.relative_to(pkg).as_posix() for x in pkg.rglob('*')}==set(files)|{'app'},
            'unexpected payload')
    for key,b in files.items():
        readback(pkg/key,b)
    return pkg/'update.py'

def stage(parent,blob,expected):
    require(len(blob)<=1024**2 and sha(blob)==expected,'ZIP SHA-256')
    directory(parent,False)
    target=parent/'AX101-RUN217-RC5-TL52-Installer'
    if os.path.lexists(target):
        return verify(target,blob,unpack(blob))
    temp=Path(tempfile.mkdtemp(prefix='.ax101-run217-',dir=str(parent)))
    try:
        directory(temp)
        archive=temp/('AX101-RUN217-RC5-TL52-Installer.zip')
        save(archive,blob)
        copy=archive.read_bytes()
        require(sha(copy)==expected,'staged ZIP SHA-256')
        files=unpack(copy)
        (temp/'pkg').mkdir(mode=0o700)
        (temp/'pkg/app').mkdir(mode=0o700)
        for key,b in files.items():
            save(temp/'pkg'/key,b)
        verify(temp,blob,files)
        for d in (temp/'pkg/app',temp/'pkg',temp):
            sync(d)
        # Both invocations can race. A complete nonempty target wins.
        require(not os.path.lexists(target),'another installation is staging')
        temp.rename(target)
        sync(parent)
        return verify(target,blob,files)
    finally:
        if temp.exists():
            shutil.rmtree(temp)

def launch(blob,expected):
    require(os.getuid()==os.geteuid()==0,'run as root')
    os.umask(0o077)
    os.chdir('/')
    path=stage(Path('/root'),blob,expected)
    print('ZIP_SHA256=PASS '+expected,flush=True)
    print('VERIFIED_INSTALLER='+str(path),flush=True)
    os.execve('/usr/bin/python3',['/usr/bin/python3','-I','-B','-X','utf8',str(path),'install','admin'],
              {'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','HOME':'/root','LC_ALL':'C'})

if __name__=='__main__':
    try:
        if 'verified_zip' not in globals():
            raise RuntimeError('use the verified RUN217 command')
        launch(verified_zip,expected_sha256)
    except Exception as err:
        sys.exit('STOP '+str(err))
