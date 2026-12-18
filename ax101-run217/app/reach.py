"""IPv4 reachability on iwx0. Explicit NSS and interface checks, no redirects or proxies."""
import errno
import hashlib
import json
import ipaddress
import queue
import secrets
import socket
import ssl
import struct
import sys
import threading
import time
from pathlib import Path
from axio import command,LINK,usable

HOSTS=('connectivitycheck.gstatic.com','cp.cloudflare.com')
WEB='example.com'
ONLINE_INTERVAL,PORTAL_INTERVAL,RETRY_INTERVAL=45,10,30
MAX_AGE=90
SWITCH_FAILURES,SWITCH_WINDOW,SWITCH_COOLDOWN=5,120,1800
BOUND=0x41  # illumos netinet/in.h IP_BOUND_IF; never use on another OS

class Unbound(Exception):
    pass

def connect(s,ip,port,kind,timeout):
    if sys.platform!='sunos5':
        raise Unbound()
    sock=socket.socket(socket.AF_INET,kind)
    try:
        try:
            index=socket.if_nametoindex(LINK)
            if not index:
                raise Unbound()
            sock.settimeout(timeout)
            sock.setsockopt(socket.IPPROTO_IP,BOUND,index)
            sock.bind((s['address'],0))
            if sock.getsockopt(socket.IPPROTO_IP,BOUND)!=index:
                raise Unbound()
        except (AttributeError,OSError) as exc:
            raise Unbound() from exc
        sock.connect((str(ipaddress.IPv4Address(ip)),port))
        if sock.getsockname()[0]!=s['address']:
            raise Unbound()
        return sock
    except BaseException:
        sock.close()
        raise

def servers():
    try:
        with open('/etc/resolv.conf','rb') as f:
            text=f.read(16384).decode('ascii','ignore')
    except OSError:
        return []
    out=[]
    for row in text.splitlines():
        p=row.split()
        if len(p)>=2 and p[0]=='nameserver':
            try:
                addr=ipaddress.IPv4Address(p[1])
                if not (addr.is_loopback or addr.is_unspecified or addr.is_multicast) and str(addr) not in out:
                    out.append(str(addr))
            except ValueError:
                continue
    return out[:3]

def question(host):
    return b''.join(bytes([len(label)])+label.encode('ascii') for label in host.split('.'))+b'\0\0\1\0\1'

def dns_name(packet,pos):
    """Bound expansion, back-references and encoded name length independently."""
    labels=[]
    end=None
    length=1
    for _ in range(128):
        if pos>=len(packet):
            raise ValueError()
        size=packet[pos]
        pos+=1
        if not size:
            return tuple(labels),end if end is not None else pos
        if size>=192:
            if pos>=len(packet):
                raise ValueError()
            ptr=((size&63)<<8)|packet[pos]
            if not 12<=ptr<pos-1:
                raise ValueError()
            if end is None:
                end=pos+1
            pos=ptr
            continue
        length+=size+1
        if size>63 or length>255 or pos+size>len(packet):
            raise ValueError()
        labels.append(packet[pos:pos+size].lower())
        pos+=size
    raise ValueError()

def answer(packet,ident,q):
    if len(packet)<12:
        raise ValueError()
    token,flags,qs,n=struct.unpack_from('!4H',packet)
    if (token!=ident or flags&0xfa0f!=0x8000 or qs!=1 or n>64
            or packet[12:12+len(q)]!=q):
        raise ValueError()
    owner,j=dns_name(packet,12)
    j+=4
    aliases={}
    addresses={}
    for _ in range(n):
        name,j=dns_name(packet,j)
        if j+10>len(packet):
            raise ValueError()
        typ,cls,ttl,length=struct.unpack_from('!HHIH',packet,j)
        j+=10
        end=j+length
        if end>len(packet):
            raise ValueError()
        if cls==1 and typ==1:
            if length!=4 or name in aliases:
                raise ValueError()
            addresses.setdefault(name,str(ipaddress.IPv4Address(packet[j:end])))
        if cls==1 and typ==5:
            alias,stop=dns_name(packet,j)
            if stop!=end or not alias or name in addresses or name in aliases:
                raise ValueError()
            aliases[name]=alias
        j=end
    for _ in range(10):
        if owner in addresses:
            return addresses[owner]
        if owner not in aliases:
            break
        owner=aliases.pop(owner)
    raise ValueError()

def cancelled(s):
    return s.get('_cancel') is not None and s['_cancel'].is_set()

def resolve(s,host,addresses):
    for ns in addresses:
        if cancelled(s):
            raise Unbound()
        token=secrets.randbits(16)
        q=question(host)
        try:
            with connect(s,ns,53,socket.SOCK_DGRAM,1.15) as sock:
                sock.send(struct.pack('!6H',token,256,1,0,0,0)+q)
                return answer(sock.recv(4096),token,q)
        except (ValueError,OSError):
            continue
    return None

def secure(s,host,ip):
    ctx=ssl.create_default_context()
    with connect(s,ip,443,socket.SOCK_STREAM,2.4) as raw:
        with ctx.wrap_socket(raw,server_hostname=host) as sock:
            path='/' if host==WEB else '/generate_204'
            sock.sendall(('GET '+path+' HTTP/1.1\r\nHost: '+host+
                          '\r\nConnection: close\r\n\r\n').encode('ascii'))
            buf=b''
            end=time.monotonic()+2.4
            while len(buf)<512 and b'\n' not in buf:
                left=end-time.monotonic()
                if left<=0:
                    raise TimeoutError()
                sock.settimeout(left)
                chunk=sock.recv(512-len(buf))
                if not chunk:
                    break
                buf+=chunk
            line=buf.partition(b'\n')[0].split()
            if b'\n' not in buf or len(line)<2 or line[0] not in (b'HTTP/1.1',b'HTTP/1.0'):
                return 'unknown'
            if host==WEB:
                return 'internet' if line[1]==b'200' else 'partial'
            return ('internet' if line[1]==b'204' else 'portal_possible' if line[1]
                    in (b'200',b'301',b'302',b'303',b'307',b'308',b'511') else 'unknown')

def one(s,host,resolvers):
    ip=resolve(s,host,resolvers)
    if not ip:
        return 'dns_down'
    if cancelled(s):
        raise Unbound()
    result=tls(s,host,ip)
    if result=='internet' and '_verified' in s:
        s['_verified'][host]=ip
    return result

def tls(s,host,ip):
    addr=ipaddress.IPv4Address(ip)
    if not addr.is_global or addr.is_multicast:
        return 'portal_possible'
    try:
        return secure(s,host,ip)
    except ssl.SSLError:
        return 'tls_error'
    except OSError as exc:
        # Trust store, file descriptors, local policy and address changes
        # are not evidence of two external outages.
        if isinstance(exc,TimeoutError) or exc.errno in (
                errno.ETIMEDOUT,errno.ECONNREFUSED,errno.ECONNRESET,
                errno.EHOSTUNREACH,errno.ENETUNREACH):
            return 'unreachable'
        return 'unknown'

# Only this constant is eligible for browser launch. Never forward a
# Location header, HTML, DNS result, URL parameters or credentials to GTK.
PORTAL_URL='http://connectivitycheck.gstatic.com/generate_204'

def intercept(s,host,resolvers):
    ip=resolve(s,host,resolvers)
    if not ip or cancelled(s):
        return 0
    a=ipaddress.IPv4Address(ip)
    if a.is_loopback or a.is_multicast or a.is_link_local or a.is_unspecified or a.is_reserved:
        return 0
    end=time.monotonic()+2
    with connect(s,ip,80,socket.SOCK_STREAM,1.5) as sock:
        sock.sendall(('GET /generate_204 HTTP/1.1\r\nHost: '+host+
                      '\r\nConnection: close\r\n\r\n').encode('ascii'))
        buf=b''
        while b'\r\n\r\n' not in buf and len(buf)<4096:
            left=end-time.monotonic()
            if left<=0 or cancelled(s):
                return 0
            sock.settimeout(left)
            part=sock.recv(4096-len(buf))
            if not part:
                return 0
            buf+=part
    head,sep,_=buf.partition(b'\r\n\r\n')
    if not sep or b'\x00' in head:
        return 0
    line,*fields=head.split(b'\r\n')
    words=line.split()
    if len(words)<2 or words[0] not in (b'HTTP/1.0',b'HTTP/1.1'):
        return 0
    if words[1]==b'511':
        return 2
    for field in fields:
        k,_,v=field.partition(b':')
        if (words[1] in (b'301',b'302',b'303',b'307',b'308') and
                k.lower()==b'location' and v.strip().lower().startswith((b'http://',b'https://',b'/'))):
            return 1
        if (words[1]==b'200' and k.lower()==b'content-type' and
                v.strip().lower().split(b';')[0]==b'text/html'):
            return 1
    return 0

def route(ip):
    # route.c RTM_GET, nonverbose, numeric. No route changes.
    rc,output=command(['/usr/sbin/route','-n','get',str(ipaddress.IPv4Address(ip))],1.5)
    interfaces=[f[1] for l in output.splitlines() if len(f:=l.split())==2 and f[0]=='interface:']
    if rc or len(interfaces)!=1:
        return 'unknown'
    return 'iwx' if interfaces==[LINK] else 'other_route'

def system(host):
    # Isolate libc/NSS in a fresh bounded process. A blocked plugin cannot
    # leave resolver threads behind or retain the previous resolver state.
    if host not in (*HOSTS,WEB):
        raise ValueError()
    script=('import socket as s,sys; print(s.getaddrinfo(sys.argv[1],443,'
            's.AF_INET,s.SOCK_STREAM)[0][4][0])')
    rc,value=command([sys.executable,'-ISB','-c',script,host],3)
    if rc:
        return None if rc in (1,124) else ''
    return str(ipaddress.IPv4Address(value.strip()))

def desktop(s,resolvers,d):
    # A cached positive NSS result alone never establishes connectivity.
    # Require ordinary web access as well as both dedicated 204 services.
    if not resolvers or cancelled(s):
        return 'unknown'
    for ns in resolvers:
        path=route(ns)
        if path!='iwx':
            return path
    for host in (WEB,*HOSTS):
        if cancelled(s):
            raise Unbound()
        ip=system(host)
        if not ip:
            return 'dns_down' if ip is None else 'unknown'
        d['nss_ok']+=1
        path=route(ip)
        if path!='iwx':
            return path
        if host==WEB:
            bound=resolve(s,host,resolvers)
            if not bound:
                return 'dns_down'
            if not ipaddress.IPv4Address(bound).is_global:
                return 'portal_possible'
        if cancelled(s):
            raise Unbound()
        state='internet' if s.get('_verified',{}).get(host)==ip else tls(s,host,ip)
        if state!='internet':
            return state if state in ('tls_error','portal_possible') else 'partial'
        d['web_ok']+=1
    return 'internet'

def resolver_id():
    digest=hashlib.sha256()
    for path in ('/etc/resolv.conf','/etc/nsswitch.conf'):
        try:
            with open(path,'rb') as f:
                digest.update(f.read(65536))
        except OSError:
            digest.update(b'-')
        digest.update(b'\0')
    return digest.hexdigest()

def check(s):
    if not usable(s) or s.get('tentative'):
        return dict(probe='offline')
    if sys.platform!='sunos5':
        return dict(probe='unknown')
    resolvers=servers()
    if s.get('dns_id') and hashlib.sha256(json.dumps(resolvers).encode()).hexdigest()!=s['dns_id']:
        return dict(probe='unknown')
    offered=s.get('lease_dns',[]) if s.get('ack_match') else []
    if not resolvers and not offered:
        return dict(probe='unknown')
    if s.get('resolver_id') and s['resolver_id']!=resolver_id():
        return dict(probe='unknown')
    s=dict(s,_verified={})
    details=dict(nss_ok=0,web_ok=0)
    outcomes=[]
    try:
        for host in HOSTS:
            if cancelled(s):
                raise Unbound()
            outcome=one(s,host,resolvers) if resolvers else 'dns_down'
            outcomes.append(outcome)

    except (Unbound,OSError,ValueError,KeyError):
        return dict(probe='unknown')
    states=set(outcomes)
    result=('internet' if states=={'internet'} and len(outcomes)==2 else
            'tls_error' if 'tls_error' in states else 'partial' if 'internet' in states else 'portal_possible' if 'portal_possible' in states
            else 'dns_down' if states=={'dns_down'} else 'unreachable' if states=={'unreachable'}
            else 'unknown')
    if result=='internet':
        try:
            result=desktop(s,resolvers,details)
        except (Unbound,OSError,ValueError,KeyError):
            result='unknown'
    if cancelled(s) or s.get('resolver_id') and s['resolver_id']!=resolver_id():
        return dict(probe='unknown')
    # Only inspect the local neighbour table. ICMP filtering is inconclusive.
    if result in ('dns_down','unreachable'):
        rc,table=command(['/usr/sbin/arp','-an'],2)
        for row in table.splitlines() if not rc else []:
            cols=row.split()
            if len(cols)>=3 and cols[:2]==[LINK,s['gateway']] and 'incomplete' in row.lower():
                result='gateway_down'
                break
    # A lease resolver can help diagnose a stale system configuration.
    # It cannot establish working application DNS on this desktop.
    alternate=None
    if result=='dns_down' and offered and not s.get('dns_match'):
        try:
            alternate=bool(resolve(s,HOSTS[0],offered))
        except (Unbound,OSError,ValueError):
            pass
    if (result not in ('internet','gateway_down') and s.get('net') and
            s['net'][2]=='none' and s.get('port_valid') and not cancelled(s)):
        points=0
        for host in HOSTS:
            try:
                points+=intercept(s,host,offered if alternate else resolvers)
            except (Unbound,OSError,ValueError):
                continue
            if points>=2:
                result='portal'
                break
    return dict(probe=result,count=len(outcomes),first=outcomes[0],last=outcomes[-1],
                lease_dns_ok=alternate,**details)

def identity(s):
    return tuple(s.get('net') or []),s.get('address'),s.get('gateway'),s.get('lease_id'),\
        s.get('epoch'),s.get('started_ns'),s.get('fw_faults'),s.get('route_id'),s.get('port_valid'),s.get('resolver_id'),s.get('dns_id'),s.get('offered_dns_id'),s.get('ack_id'),tuple(s.get('gateways',()))

class Watch:
    """One bounded worker, no queued jobs. Consume results in the serial manager."""
    def __init__(self,clock,probe=check):
        self.clock=clock
        self.probe=probe
        self.out=queue.Queue(1)
        self.ticket=0
        self.busy=False
        self.reset(None)
    def reset(self,key):
        if hasattr(self,"cancel"):
            self.cancel.set()
        self.cancel=threading.Event()
        self.key=key
        self.ticket+=1
        self.due=0
        self.status='unknown'
        self.error_kind=None
        self.failures=0
        self.first=None
        self.last=None
    def request(self,s):
        # A manual measurement never adopts an older in-flight or queued
        # response. Keep its slot occupied until the producer has returned.
        key=identity(s)
        if key!=self.key or self.last is not None and self.clock()-self.last>MAX_AGE:
            self.reset(key)
        else:
            self.cancel.set()
            self.cancel=threading.Event()
            self.ticket+=1
            self.last=None
            self.due=0
        self.status='checking'
        return key,self.ticket

    def stamp(self):
        return self.key,self.ticket,self.status,self.last

    def tick(self,s,enabled,log):
        key=identity(s) if enabled else None
        now=self.clock()
        if key!=self.key or self.last is not None and now-self.last>MAX_AGE:
            self.reset(key)
        try:
            ticket,r,start=self.out.get_nowait()
            self.busy=False
            if ticket==self.ticket and key and now-start<=30:
                self.last=now
                self.status=r['probe']
                dns=(self.status=='dns_down' and r.get('count')==len(HOSTS)
                     and r.get('first')==r.get('last')=='dns_down')
                if self.status=='unreachable' or dns:
                    if self.error_kind!=self.status:
                        self.failures=0
                    self.error_kind=self.status
                    if not self.failures:
                        self.first=now
                    self.failures+=1
                    if self.failures<3 and not dns:
                        self.status='temporary'
                else:
                    self.failures=0
                    self.first=None
                self.due=now+(ONLINE_INTERVAL if self.status=='internet' else PORTAL_INTERVAL if self.status=='portal' else RETRY_INTERVAL)
                log('probe',state=s,ms=int((now-start)*1000),phase=self.status,
                    attempt=self.failures,**r)
            elif ticket==self.ticket and key:
                self.reset(key)
        except queue.Empty:
            pass
        if key and not self.busy and now>=self.due:
            self.busy=True
            self.status='checking'
            def job(snapshot,ticket):
                try:
                    r=self.probe(snapshot)
                except Exception:
                    r=dict(probe='unknown')
                self.out.put_nowait((ticket,r,now))
            try:
                threading.Thread(target=job,args=(dict(s,_cancel=self.cancel),self.ticket),daemon=True,name='ax217-reach').start()
            except RuntimeError:
                self.busy=False
                self.status='unknown'
                self.due=now+60
    def prolonged(self):
        return (not self.busy and (self.status=='unreachable' or
                self.status==self.error_kind=='dns_down') and self.failures>=SWITCH_FAILURES
                and self.clock()-self.first>=SWITCH_WINDOW and self.clock()-self.last<RETRY_INTERVAL)
