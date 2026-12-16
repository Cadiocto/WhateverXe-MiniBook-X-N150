"""Private per-user storage. v1.3.1 files stay readable across rollback."""
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
from axio import bssid,target

def private(path):
    path=Path(path)
    path.mkdir(mode=0o700,parents=True,exist_ok=True)
    s=path.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:
        raise PermissionError('private directory')
    if path.resolve()!=path.absolute():
        raise PermissionError('symlink path')
    return path

def read(path):
    fd=os.open(str(path),os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(fd)
        if (not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.getuid()
                or s.st_mode&0o077 or s.st_size>4096):
            raise PermissionError('private file')
        return f.read(4097).decode()

def write(path,data,mode=0o600):
    fd,temp=tempfile.mkstemp(dir=str(path.parent),prefix='.ax-')
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(data.encode())
            f.flush()
            os.fchmod(fd,mode)
            os.fsync(fd)
        os.replace(temp,path)
    finally:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass

def derive(net,password):
    if not isinstance(password,str) or not 8<=len(password.encode())<=63:
        raise ValueError('passphrase length')
    return hashlib.pbkdf2_hmac('sha1',password.encode(),net[0].encode(),4096,32).hex()

class Profiles:
    def __init__(self,home):
        self.base=private(Path(home)/'.config/ax101-wifi')
        self.old=private(self.base/'profiles')
        self.new=private(self.base/'run216')

    def last(self):
        for p in (self.new/'last',self.base/'last-profile'):
            try:
                return bssid(read(p).strip())
            except FileNotFoundError:
                continue
        return None

    def all(self):
        import re
        ret={}
        for d in (self.old,self.new):
            for p in sorted(d.glob('*.json'))[:256]:
                try:
                    v=json.loads(read(p))
                    net=target(v['ssid'],v['bssid'],'wpa')
                    if net[1].replace(':','-')+'.json'!=p.name:
                        continue
                    if d==self.new:
                        if not re.fullmatch('[a-f0-9]{64}',v['pmk']):
                            continue
                    elif not 8<=len(v['password'].encode())<=63:
                        continue
                    ret[net[1]]=net
                except (ValueError,OSError,TypeError,KeyError,AttributeError):
                    continue
        return ret

    def get(self,net):
        name=net[1].replace(':','-')+'.json'
        for d in (self.new,self.old):
            try:
                v=json.loads(read(d/name))
            except FileNotFoundError:
                continue
            if target(v['ssid'],v['bssid'],'wpa')!=net:
                raise ValueError('profile identity')
            return v['pmk'] if d==self.new else derive(net,v['password'])
        raise ValueError('missing profile')

    def save(self,net,pmk):
        import re
        if target(*net)!=net or net[2]!='wpa' or not re.fullmatch('[a-f0-9]{64}',pmk):
            raise ValueError('invalid')
        write(self.new/(net[1].replace(':','-')+'.json'),
              json.dumps(dict(ssid=net[0],bssid=net[1],pmk=pmk)))
        self.select(net)

    def select(self,net):
        write(self.new/'last',net[1])

    def forget(self,net):
        for d in (self.old,self.new):
            p=d/(net[1].replace(':','-')+'.json')
            try:
                v=json.loads(read(p))
                if v['ssid']==net[0] and bssid(v['bssid'])==net[1]:
                    p.unlink()
            except FileNotFoundError:
                pass
        for p in (self.new/'last',self.base/'last-profile'):
            try:
                if bssid(read(p).strip())==net[1]:
                    p.unlink()
            except FileNotFoundError:
                pass

    def manual(self,flag=None):
        path=self.new/'manual-off'
        if flag is not None:
            write(path,'1' if flag else '0')
        try:
            return read(path)!='0'
        except FileNotFoundError:
            return False
