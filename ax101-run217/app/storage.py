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

    def owners(self,aps,saved):
        # Lazy, rollback-readable migration. Nothing is copied onto
        # disk for a roaming BSSID. Forgetting the owner revokes all aliases.
        # An ambiguous legacy ESS needs a manual choice, even if priority
        # differs. Never expose a key to GTK to do this comparison.
        by_name={}
        for n in saved.values():
            by_name.setdefault(n[0],[]).append(n)
        conflicts={a['net'][1] for a in aps if a['net'][1] in saved
                   and saved[a['net'][1]]!=a['net']}
        seen={}
        for a in aps:
            n=a['net']
            if seen.setdefault(n[1],n)!=n:
                conflicts.add(n[1])
        owners={}
        for a in aps:
            n=a['net']
            if n[2]!='wpa' or n[1] in conflicts:
                continue
            if saved.get(n[1])==n:
                owners[tuple(n)]=n
                continue
            group=by_name.get(n[0],())
            if (a.get('psk') is True and len(group)==1 and
                    group[0][1] not in conflicts and n[1] not in saved):
                owners[tuple(n)]=group[0]
        return owners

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

# Cross-process guard. No SSID, BSSID, address, password or key on disk here.
# A boot change or loss of the kstat source alone cannot certify a fresh lease.
def mark(salt,value):
    return hashlib.sha256((salt+json.dumps(value,separators=(',',':'))).encode()).hexdigest()

def load_guard(path):
    import re
    try:
        g=json.loads(read(path))
    except FileNotFoundError:
        return None
    if not isinstance(g,dict) or not all(isinstance(g.get(k),str)
            and re.fullmatch('[a-f0-9]{64}',g[k]) for k in ('salt','target','lease','source')):
        raise ValueError('lease guard')
    return g

def persist_guard(folder,old,net,boot):
    import secrets
    salt=secrets.token_hex(32)
    g=dict(salt=salt,source=mark(salt,old.get('net')),target=mark(salt,net),
           lease=mark(salt,old.get('lease_id') or ''),boot=boot if isinstance(boot,str) else '')
    return save_guard(folder,g)

def save_guard(folder,g):
    write(folder/'lease-pending',json.dumps(g))
    fd=os.open(str(folder),os.O_RDONLY)
    try:
        try:
            os.fsync(fd)
        except OSError as e:
            if e.errno!=22:
                raise
    finally:
        os.close(fd)
    return g

def guarded(g,s):
    if not g or not s.get('net'):
        return False
    return mark(g['salt'],s['net'])!=g['source']

def new_epoch(g,s):
    return bool(s.get('lease_id') and g['lease']!=mark(g['salt'],'')
                and g['lease']!=mark(g['salt'],s['lease_id']))

# Only an association-specific START can originate proof. Counter resets
# at renew are normal after a confirmed BOUND (dhcpagent/renew.c).
def same_run(guard,s,boot):
    return bool(guard and guard.get('strict') and s.get('started_ns') and s.get('net')
                and guard.get('boot')==boot
                and guard.get('run')==[s['epoch'],s['started_ns']]
                and guard.get('ess')==mark(guard['salt'],s['net'][::2]))

def proven(guard,s,boot):
    if not same_run(guard,s,boot) or not guard.get('issued') or s.get('ack_match') is not True:
        return False
    if guard.get('confirmed'):
        return s.get('lease') in ('BOUND','RENEWING','REBINDING')
    return bool(s.get('lease')=='BOUND' and s.get('dhcp_sent',0)>0 and s.get('dhcp_recv',0)>0
                and s.get('onlink') and not s.get('tentative')
                and guard['target']==mark(guard['salt'],s['net']))
