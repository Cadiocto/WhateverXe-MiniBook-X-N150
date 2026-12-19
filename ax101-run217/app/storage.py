"""Private per-user storage. v1.3.1 files stay readable across rollback."""
import hashlib
import hmac
import re
import json
import os
from pathlib import Path
import stat
import tempfile
from axio import read_gap, response_evidence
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

def profile_id(net):
    if target(*net)!=net or net[2]!='wpa':
        raise ValueError('profile identity')
    return hashlib.sha256(json.dumps(net).encode()).hexdigest()

def open_path(folder,net):
    if target(*net)!=net or net[2]!='none':
        raise ValueError('open identity')
    return folder/(hashlib.sha256(json.dumps(net).encode()).hexdigest()+'.open')

def open_entry(path):
    data=json.loads(read(path))
    if (not isinstance(data,dict) or set(data)!={'policy','net','auto','priority'}
            or data['policy']!='open-148' or not isinstance(data['net'],list)
            or path!=open_path(path.parent,data['net']) or type(data['auto'])!=bool
            or type(data['priority'])!=int or not 0<=data['priority']<=9):
        raise ValueError('open policy')
    return data['net'],data['auto'],data['priority']

def sync_folder(folder):
    fd=os.open(str(folder),os.O_RDONLY)
    try:
        try:
            os.fsync(fd)
        except OSError as e:
            if e.errno!=22: # EINVAL on filesystems without directory fsync
                raise
    finally:
        os.close(fd)

def hold_path(folder,key):
    # No key material or network names in transaction markers.
    name=key if isinstance(key,str) else hashlib.sha256(json.dumps(key).encode()).hexdigest()
    if not re.fullmatch('[a-z]+|[0-9a-f]{64}',name):
        raise ValueError('policy id')
    return folder/('hold-'+name)

def held(path):
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False

def arm(path):
    try:
        fd=os.open(str(path),os.O_EXCL|os.O_CREAT|os.O_WRONLY,0o600)
    except FileExistsError:
        if read(path)!='':
            raise ValueError('policy marker')
    else:
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    sync_folder(path.parent)

def finish(path):
    sync_folder(path.parent)
    path.unlink()
    sync_folder(path.parent)

def profile_policy(folder,net,change=None):
    denied=change is None and held(hold_path(folder,net))
    if net[2]=='none':
        path=open_path(folder,net)
        if change is None:
            try:
                entry=open_entry(path)
            except FileNotFoundError:
                return False,0
            return (False,entry[2]) if denied else entry[1:]
        auto,prio=change
        if type(auto)!=bool or type(prio)!=int or not 0<=prio<=9:
            raise ValueError('open policy')
        write(path,json.dumps(dict(policy='open-148',net=net,auto=auto,priority=prio)))
        if open_entry(path)!=(net,auto,prio):
            raise OSError('open policy readback')
        return auto,prio
    path=folder/(profile_id(net)+'.prefs')
    if change is None:
        try:
            change=json.loads(read(path))
        except FileNotFoundError:
            return not denied,0
        if not isinstance(change,list):
            raise ValueError('profile policy')
        save=False
    else:
        save=True
    auto,priority=change
    if type(auto)!=bool or type(priority)!=int or not 0<=priority<=9:
        raise ValueError('profile policy')
    if save:
        value=json.dumps([auto,priority])
        write(path,value)
        if read(path)!=value:
            raise OSError('profile readback')
    return (False,priority) if denied else (auto,priority)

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

    def _record(self,d,p):
        v=json.loads(read(p))
        net=target(v['ssid'],v['bssid'],'wpa')
        if net[1].replace(':','-')+'.json'!=p.name:
            raise ValueError('profile identity')
        if d==self.new:
            key=v['pmk']
            if not isinstance(key,str) or not re.fullmatch('[a-f0-9]{64}',key):
                raise ValueError('profile key')
        else:
            key=v['password']
            if not isinstance(key,str) or not 8<=len(key.encode())<=63:
                raise ValueError('profile password')
        return net,key

    def _inventory(self):
        # The effective file is the same one used by get(). A damaged
        # override cannot reveal an older, otherwise hidden, credential.
        ret={}
        complete=True
        for d in (self.old,self.new):
            files=sorted(d.glob('*.json'))
            if len(files)>256:
                complete=False
            for p in files[:256]:
                try:
                    net,_=self._record(d,p)
                    ret[net[1]]=net
                except (ValueError,OSError,TypeError,KeyError,AttributeError):
                    complete=False
                    ret.pop(p.stem.replace('-',':'),None)
        return ret,complete

    def all(self):
        return self._inventory()[0]

    def displayed(self,protected=None):
        if protected is None:
            protected=self.all()
        entries={}
        for path in sorted(self.new.glob('*.open'))[:256]:
            try:
                net,_,_=open_entry(path)
                entries[net[1]]=net if net[1] not in entries else None
            except (ValueError,OSError,TypeError,KeyError,AttributeError):
                continue
        return {**{k:v for k,v in entries.items() if v},**protected}

    def granted(self,aps):
        protected,complete=self._inventory()
        if not complete:
            return {}
        saved=self.displayed(protected)
        allowed={}
        for a in aps:
            n=a['net']
            if (n[2]!='none' or saved.get(n[1])!=n or a.get('psk',False) is not False or
                    any(p[0]==n[0] for p in protected.values()) or
                    any((b['net'][1]==n[1] and (b['net']!=n or b.get('psk',False) is not False))
                        or (b['net'][0]==n[0] and b['net'][2]!='none') for b in aps)):
                continue
            try:
                if profile_policy(self.new,n)[0]:
                    allowed[n[1]]=n
            except (ValueError,OSError,TypeError,KeyError,AttributeError):
                continue
        return allowed

    def _revoked(self,net):
        return self.new/(profile_id(net)+'.forgotten')

    def _equivalent(self,group):
        # Work only in the serial worker. Compare the effective PMK of
        # RUN215 password files and later PMK files. Never export it.
        first=group[0]
        policy=profile_policy(self.new,first)
        if len(group)>1:
            key=self.get(first)
            for net in group[1:]:
                if (profile_policy(self.new,net)!=policy or
                        not hmac.compare_digest(self.get(net),key)):
                    return None
        return first

    def resolve(self,aps,saved):
        """Return automatic bindings and explicit choices, both identity-only."""
        saved={k:n for k,n in saved.items() if n[2]=='wpa'}
        by_name={}
        for n in saved.values():
            by_name.setdefault(n[0],[]).append(n)
        conflicts=set()
        seen={}
        for a in aps:
            n=a['net']
            signature=(tuple(n),a.get('psk') is True)
            if ((n[1] in saved and saved[n[1]]!=n) or
                    seen.setdefault(n[1],signature)!=signature or
                    (n[2]=='wpa' and 'psk' in a and a['psk'] is not True)):
                conflicts.add(n[1])
        owners,manual={},{}
        checked={}
        complete=None
        for a in aps:
            n=a['net']
            if n[2]!='wpa' or n[1] in conflicts:
                continue
            if saved.get(n[1])==n:
                owners[tuple(n)]=n
                continue
            group=by_name.get(n[0])
            if not group or a.get('psk') is not True or n[1] in saved:
                continue
            if complete is None:
                current,complete=self._inventory()
                complete=complete and current==saved
            if not complete or any(v[1] in conflicts for v in group):
                continue
            try:
                self._revoked(n).lstat()
            except FileNotFoundError:
                pass
            except OSError:
                continue
            else:
                continue
            if n[0] not in checked:
                group.sort(key=lambda v:v[1])
                try:
                    checked[n[0]]=self._equivalent(group)
                except (ValueError,OSError,TypeError,KeyError,AttributeError):
                    checked[n[0]]=None
            if checked[n[0]] is not None:
                owners[tuple(n)]=checked[n[0]]
            manual[tuple(n)]=tuple(group)
        return owners,manual

    def owners(self,aps,saved):
        return self.resolve(aps,saved)[0]

    def get(self,net):
        name=net[1].replace(':','-')+'.json'
        for d in (self.new,self.old):
            try:
                stored,key=self._record(d,d/name)
            except FileNotFoundError:
                continue
            if stored!=net:
                raise ValueError('profile identity')
            return key if d==self.new else derive(net,key)
        raise ValueError('missing profile')

    def save(self,net,pmk):
        import re
        if target(*net)!=net or net[2]!='wpa' or not re.fullmatch('[a-f0-9]{64}',pmk):
            raise ValueError('invalid')
        for other in self.displayed().values():
            if other[2]=='none' and (other[0]==net[0] or other[1]==net[1]):
                profile_policy(self.new,other,(False,0))
        write(self.new/(net[1].replace(':','-')+'.json'),
              json.dumps(dict(ssid=net[0],bssid=net[1],pmk=pmk)))
        try:
            self._revoked(net).unlink()
        except FileNotFoundError:
            pass
        self.select(net)

    def select(self,net):
        write(self.new/'last',net[1])

    def forget(self,net):
        if net[2]=='none':
            open_path(self.new,net).unlink(missing_ok=True)
            return
        # Without this marker a remaining sibling would make the
        # forgotten BSSID eligible again as a newly observed address.
        write(self._revoked(net),'1')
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
    if 'departure' in g:
        w=g['departure']
        if (not isinstance(w,list) or len(w)!=5 or type(w[0]) is not int or type(w[1]) is not bool
                or any(type(n) is not int or not 0<=n<2**32 for n in w[2:])
                or not g.get('client') or g.get('confirmed') or g.get('boot_bound')
                or not isinstance(g.get('run'),list) or g['run'][:1]!=[1]):
            raise ValueError('departure scope')
    if 'cached_ack' in g and (not g.get('boot_bound') or not isinstance(g['cached_ack'],str)
            or not re.fullmatch('[a-f0-9]{64}',g['cached_ack'])):
        raise ValueError('cached ack')
    if 'boot_bound' in g and (g['boot_bound'] is not True or not g.get('client')
            or g.get('confirmed') or not isinstance(g.get('run'),list) or g['run'][:1]!=[1]):
        raise ValueError('first port')
    if 'prior_ack' in g:
        v=g['prior_ack']
        if (not isinstance(v,list) or len(v)!=2 or
                not all(isinstance(x,str) and re.fullmatch('[a-f0-9]{64}',x) for x in v)):
            raise ValueError('prior ack')
    if 'move' in g:
        import math
        m=g['move']
        if not isinstance(m,dict) or type(m.get('spent')) is not bool:
            raise ValueError('move guard')
        if set(m)!={'spent'} or not m['spent']:
            if (set(m)!={'salt','stamp','at','spent'} or type(m['at']) not in (int,float)
                    or not 0<=m['at']<1e12 or not math.isfinite(m['at'])
                    or not all(isinstance(m[k],str) and re.fullmatch('[a-f0-9]{64}',m[k])
                               for k in ('salt','stamp'))):
                raise ValueError('move receipt')
    if 'next_port' in g:
        t=g['next_port']
        if (not isinstance(t,dict) or set(t)!={'epoch','salt','stamp','at'} or
                type(t['epoch']) is not int or not 0<=t['epoch']<2**32 or
                type(t['at']) not in (int,float) or not 0<=t['at']<1e12 or
                not all(isinstance(t[k],str) and re.fullmatch('[a-f0-9]{64}',t[k])
                        for k in ('salt','stamp'))):
            raise ValueError('next port')
    if 'client' in g:
        c=g['client']
        if (not isinstance(c,dict) or g.get('strict') is not True or g.get('issued') is not True
                or type(g.get('confirmed')) is not bool or not g.get('move',{}).get('spent')
                or any(not isinstance(c[k],str) or not re.fullmatch('[a-f0-9]{64}',c[k])
                       for k in ('address','term','transaction','reboot','exit') if k in c)
                or 'vacated' in c and c['vacated'] is not True
                or 'exit' in c and c.get('origin')!=''
                or set(c)-{'address','term','transaction','reboot','vacated','exit'}!={'stamp','agent','origin','salt','run_key','sent','recv','bad','bound','lost','primary'}
                or type(c['lost']) is not bool or c['primary'] is not None and type(c['primary']) is not bool
                or any(type(c[k]) is not int or not 0<=c[k]<2**32 for k in ('sent','recv','bad'))
                or not all(isinstance(c[k],str) and re.fullmatch('[a-f0-9]{64}',c[k])
                           for k in ('salt','stamp','agent','run_key'))
                or not all(isinstance(c[k],str) and (not c[k] or re.fullmatch('[a-f0-9]{64}',c[k]))
                           for k in ('origin','bound'))):
            raise ValueError('client receipt')
    return g

def persist_guard(folder,old,net,boot):
    import secrets
    salt=secrets.token_hex(32)
    g=dict(salt=salt,source=mark(salt,old.get('net')),target=mark(salt,net),
           lease=mark(salt,old.get('lease_id') or ''),boot=boot if isinstance(boot,str) else '')
    return save_guard(folder,g)

def save_guard(folder,g):
    write(folder/'lease-pending',json.dumps(g))
    sync_folder(folder)
    return g

def guarded(g,s):
    if not g or not s.get('net'):
        return False
    return mark(g['salt'],s['net'])!=g['source']

def new_epoch(g,s):
    return bool(s.get('lease_id') and g['lease']!=mark(g['salt'],'')
                and g['lease']!=mark(g['salt'],s['lease_id']))

# Only a witnessed START or a verified first-port exchange. Counter resets
# at renew are normal after a confirmed BOUND (dhcpagent/renew.c).
def same_run(guard,s,boot):
    return bool(guard and guard.get('strict') and s.get('started_ns') and s.get('net')
                and guard.get('boot')==boot
                and guard.get('run')==[s['epoch'],s['started_ns']]
                and guard.get('ess')==mark(guard['salt'],s['net'][::2]))

def client_observation(c,s,confirmed=False,refresh=False,local=False,cached=None):
    """Client continuity is distinct from the current route and ACK usability."""
    v=c.copy()
    salt=c['salt']
    radio=[s.get(k) for k in ('net','epoch','started_ns','stops','fw_faults','fw_file')]
    codes=s.get('rcs',{})
    observed=codes.get('dhcp')
    if (c['run_key']!=mark(salt,radio) or s.get('managed') and not codes.get('nwam')
            or s.get('client_unsafe') or s.get('config') not in ('dhcp','missing','unknown')
            or observed==2 and s.get('client_attached',False) is False):
        v['lost']=True
    if observed==0:
        current=[s.get('dhcp_'+k,0) for k in ('sent','recv','bad')]
        agent=s.get('agent_id','local')
        phase=s['lease']
        bound=mark(salt,[s.get('address'),s.get('lease_id'),s['ack_id']]) if (
                s.get('address') and s.get('ack_id')) else ''
        # A renewal starts a new packet counter interval. Admit a reset
        # only with independent lease continuity in this exact RUN.
        renewed=(confirmed and phase in ('BOUND','RENEWING','REBINDING') and bound
                 and s.get('ack_address_match',True) and (
                 phase!='BOUND' and bound==c['bound'] or
                 bound!=c['bound'] and s.get('ack_match') and s.get('onlink')
                 and response_evidence(s)))
        # If the first BOUND lacked its route, a witnessed EXTEND may
        # complete before this port ever passed its first usable sample.
        if ((refresh is True or local) and phase=='BOUND' and bound and c.get('transaction')
                and c['transaction']!=mark(salt,s['ack_id']) and c.get('address')==mark(salt,s['address'])
                and (local or s.get('onlink') and s.get('ack_match')) and s.get('ack_address_match') is True
                and response_evidence(s)):
            renewed=True
        reboot=(confirmed and phase=='INIT_REBOOT' and c.get('transaction')
                and (not s.get('ip') or mark(salt,s['address'])==c.get('address')))
        if reboot:
            v['reboot']=c['transaction']
        if (agent and c['agent']!=mark(salt,agent)
                or s.get('client_attached') is False
                or c['primary'] not in (None,bool(s.get('primary')))
                or any(type(n) is not int or n<0 or n>=2**32 or n<x and not (renewed or reboot)
                       for n,x in zip(current,[c['sent'],c['recv'],c['bad']]))):
            v['lost']=True
        elif agent:
            v.update(sent=current[0],recv=current[1],bad=current[2],primary=bool(s.get('primary')))
        if phase=='BOUND' and bound:
            tx=mark(salt,s['ack_id'])
            if (renewed and c.get('reboot') and c['reboot']!=tx and
                    s.get('ack_match') and s.get('onlink') and response_evidence(s)):
                v.pop('reboot',None)
            v.update(bound=bound,address=mark(salt,s['address']),term=mark(salt,s.get('lease_id')),transaction=tx)
        # An observed rejected/cached BOUND was never an accepted lease.
        # Let this same unconfirmed client continue to a different transaction.
        replacing=bool(not confirmed and cached and cached==c.get('transaction')
                       and (phase in ('INIT_REBOOT','SELECTING','REQUESTING','PRE_BOUND')
                            or phase=='BOUND' and bound and response_evidence(s)
                            and v.get('transaction')!=cached))
        if c['bound'] and (phase!='BOUND' or v['bound']!=c['bound']) and not (renewed or reboot or replacing):
            v['lost']=True
    return v

def separated(c,s,net):
    """Lost carrier is neither a fresh RUN nor a release of the LIF."""
    v=c.copy()
    codes=s.get('rcs',{})
    salt=c['salt']
    radio=[net]+[s.get(k) for k in ('epoch','started_ns','stops','fw_faults','fw_file')]
    if (not net or c['run_key']!=mark(salt,radio) or s.get('client_unsafe')
            or s.get('managed') and not codes.get('nwam')
            or s.get('config') not in ('dhcp','missing','unknown')
            or codes.get('dhcp')==2 and s.get('client_attached',False) is False):
        v['lost']=True
    if codes.get('dhcp')==0:
        agent=s.get('agent_id','local')
        if (agent and mark(salt,agent)!=c['agent'] or s.get('client_attached') is False
                or c['primary'] not in (None,bool(s.get('primary')))):
            v['lost']=True
        for key in ('sent','recv','bad'):
            n=s.get('dhcp_'+key,0)
            if type(n) is not int or not c[key]<=n<2**32:
                v['lost']=True
            else:
                v[key]=n
        if c['bound'] and (s.get('ip') and mark(salt,s.get('address'))!=c.get('address')
                or s.get('lease_id') and mark(salt,s['lease_id'])!=c.get('term')):
            v['lost']=True
    return v

def proven(guard,s,boot):
    if read_gap(s) or s.get('duplicate_flag') or s.get('managed') or s.get('config')!='dhcp':
        return False
    if not same_run(guard,s,boot) or guard.get('departure') or not guard.get('issued') or s.get('ack_match') is not True:
        return False
    previous=guard.get('prior_ack')
    if previous and s.get('ack_id') and mark(previous[0],s['ack_id'])==previous[1]:
        return False
    c=guard.get('client')
    if guard.get('boot_bound'):
        if (not c or s.get('client_busy') or s.get('other_default') or s.get('duplicate_flag')
                or s.get('carrier') is False or s.get('interface_up') is False
                or s.get('port_valid') is not True or s.get('leaving') or s.get('checking_radio')
                or s.get('client_attached') is not True or not s.get('agent_id')
                or s.get('ack_rc') or s.get('ack_address_match') is not True or not s.get('address')
                or not s.get('ip') or not s.get('route') or not s.get('gateway')
                or s.get('gateways')!=[s['gateway']] or not response_evidence(s)):
            return False
    if guard.get('cached_ack') and (not c or mark(c['salt'],s.get('ack_id'))==guard['cached_ack']):
        return False
    if (c and (c.get('reboot') or s.get('rcs',{}).get('dhcp')!=0 or not s.get('agent_id','local') or
               s.get('client_attached',True) is not True or client_observation(c,s,guard.get('confirmed'),guard.get('refresh'))['lost']) or
            ('ack_id' in s or guard.get('move')) and not s.get('ack_id')):
        return False
    if guard.get('confirmed'):
        return s.get('lease') in ('BOUND','RENEWING','REBINDING')
    return bool(s.get('lease')=='BOUND' and response_evidence(s)
                and s.get('onlink') and not s.get('tentative')
                and guard['target']==mark(guard['salt'],s['net']))
