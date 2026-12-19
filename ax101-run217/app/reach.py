"""IPv4 reachability on iwx0. Explicit NSS and interface checks, no redirects or proxies."""
import errno
import io
import http.client
import re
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
WEB='www.python.org'
BACKUP='www.debian.org'
ONLINE_INTERVAL,PORTAL_INTERVAL,RETRY_INTERVAL=45,10,30
MAX_AGE=90
SWITCH_FAILURES,SWITCH_WINDOW,SWITCH_COOLDOWN=5,120,1800
BOUND=0x41  # illumos netinet/in.h IP_BOUND_IF; never use on another OS

class Unbound(Exception):
    pass

def connect(s,ip,port,kind,timeout):
    if sys.platform!='sunos5':
        raise Unbound()
    # Recheck the effective route at connect, including UDP resolvers.
    if '_end' in s:
        remaining(s,1)
        if route(ip)!='iwx':
            raise Unbound()
    sock=socket.socket(socket.AF_INET,kind)
    try:
        try:
            index=socket.if_nametoindex(LINK)
            if not index:
                raise Unbound()
            sock.settimeout(remaining(s,timeout))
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
            raw=f.read(16385)
            if len(raw)>16384:
                return []
            text=raw.decode('ascii','replace')
    except OSError:
        return []
    out=[]
    for row in text.splitlines():
        p=row.split()
        if len(p)>=2 and p[0]=='nameserver':
            try:
                addr=ipaddress.IPv4Address(p[1])
                if addr.is_loopback or addr.is_unspecified or addr.is_multicast or addr.is_reserved:
                    return []
                if str(addr) not in out:
                    out.append(str(addr))
            except ValueError:
                # libc could use this IPv6 or unrecognised resolver outside
                # of the v4 path we can prove. Do not silently skip it.
                return []
    return out if len(out)<=3 else []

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
                sock.settimeout(remaining(s,1.15))
                sock.send(struct.pack('!6H',token,256,1,0,0,0)+q)
                return answer(sock.recv(4096),token,q)
        except (ValueError,OSError) as exc:
            if '_detail' in s:
                s['_detail'][s['_slot']+'_error']=('timeout' if isinstance(exc,TimeoutError)
                    else 'dns_reply' if isinstance(exc,ValueError) else 'io')
            continue
    return None

def response(s,sock,page):
    """Bound the entire exchange. Only a payload octet counts, never framing."""
    end=time.monotonic()+2.4
    buf=bytearray()

    def more(limit):
        while True:
            left=end-time.monotonic()
            if left<=0:
                raise TimeoutError()
            sock.settimeout(remaining(s,min(.25,left)))
            try:
                block=sock.recv(min(limit,2048))
            except socket.timeout:
                continue
            remaining(s,1)
            if time.monotonic()>=end:
                raise TimeoutError()
            if not block:
                raise ValueError('short HTTP response')
            buf.extend(block)
            return

    def take(sep,limit):
        while True:
            pos=buf.find(sep)
            if pos>=0:
                if pos+len(sep)>limit:
                    raise ValueError('HTTP limit')
                data=bytes(buf[:pos])
                del buf[:pos+len(sep)]
                return data
            if len(buf)>=limit:
                raise ValueError('HTTP limit')
            more(limit-len(buf))

    # parse_headers alone accepts EOF, continuation lines and bare LF.
    # Require the actual wire terminator before handing it to the stdlib.
    lines=take(b'\r\n\r\n',16384).split(b'\r\n')
    status=re.fullmatch(rb'HTTP/1\.[01] ([1-5][0-9]{2}) [^\x00-\x08\x0a-\x1f\x7f]*',lines[0])
    if not status or any(not re.fullmatch(
            rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+:[^\x00-\x08\x0a-\x1f\x7f]*",f) for f in lines[1:]):
        raise ValueError('invalid HTTP field')
    fields=http.client.parse_headers(io.BytesIO(b'\r\n'.join(lines[1:])+b'\r\n\r\n'))
    code=int(status.group(1))
    if '_detail' in s:
        s['_detail'][s['_slot']+'_http']=code
    sizes=fields.get_all('Content-Length',[])
    enc=fields.get_all('Transfer-Encoding',[])
    if (fields.defects or len(sizes)>1 or len(enc)>1 or (sizes and enc)
            or sizes and not re.fullmatch(r'[0-9]{1,19}',sizes[0].strip())
            or enc and (enc[0].strip().lower()!='chunked' or not lines[0].startswith(b'HTTP/1.1 '))):
        raise ValueError('invalid HTTP framing')
    size=int(sizes[0]) if sizes else None
    if code==204 and (enc or size or buf):
        raise ValueError('nonempty 204')
    if page and code==200:
        if enc:
            chunk=take(b'\r\n',1024)
            # The first chunk must contain data. Extensions are metadata.
            token=rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+"
            ext=rb'(?:[ \t]*;[ \t]*'+token+rb'(?:[ \t]*=[ \t]*(?:'+token+rb'|"(?:[^"\\\x00-\x1f\x7f]|\\[ -~])*"))?)*'
            match=re.fullmatch(rb'([0-9A-Fa-f]{1,16})'+ext,chunk)
            if not match or int(match.group(1),16)==0:
                raise ValueError('empty or invalid chunk')
        if size==0:
            raise ValueError('empty page')
        if not buf:
            more(1)
    remaining(s,1)
    return code

def secure(s,host,ip):
    ctx=ssl.create_default_context()
    with connect(s,ip,443,socket.SOCK_STREAM,2.4) as raw:
        raw.settimeout(remaining(s,2.4))
        with ctx.wrap_socket(raw,server_hostname=host) as sock:
            page=host in (WEB,BACKUP)
            path='/' if page else '/generate_204'
            sock.settimeout(remaining(s,2.4))
            sock.sendall(('GET '+path+' HTTP/1.1\r\nHost: '+host+
                          '\r\nConnection: close\r\n\r\n').encode('ascii'))
            try:
                code=response(s,sock,page)
            except (ValueError,http.client.HTTPException):
                if '_detail' in s:
                    s['_detail'][s['_slot']+'_error']='bad_http'
                return 'unknown'
            if page:
                return 'internet' if code==200 else 'partial'
            return ('internet' if code==204 else 'portal_possible' if code
                    in (200,301,302,303,307,308,511) else 'unknown')

def one(s,host,resolvers):
    ip=resolve(s,host,resolvers)
    if not ip:
        return 'dns_down'
    if cancelled(s):
        raise Unbound()
    if '_end' in s:
        path=route(ip)
        if path!='iwx':
            return path
    return tls(s,host,ip)

def tls(s,host,ip):
    addr=ipaddress.IPv4Address(ip)
    if not addr.is_global or addr.is_multicast:
        return 'portal_possible'
    try:
        return secure(s,host,ip)
    except ssl.SSLError as exc:
        if '_detail' in s:
            s['_detail'][s['_slot']+'_error']='certificate' if isinstance(exc,ssl.SSLCertVerificationError) else 'tls'
        return 'tls_error'
    except OSError as exc:
        # Trust store, file descriptors, local policy and address changes
        # are not evidence of two external outages.
        if '_detail' in s:
            s['_detail'][s['_slot']+'_error']='timeout' if isinstance(exc,TimeoutError) else 'io'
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
    if '_end' in s and route(ip)!='iwx':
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
            sock.settimeout(remaining(s,left))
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

_nss=threading.local()

def system(host):
    # Isolate libc/NSS in a fresh bounded process. A blocked plugin cannot
    # leave resolver threads behind or retain the previous resolver state.
    if host not in (*HOSTS,WEB,BACKUP):
        raise ValueError()
    script=('import socket as s,sys; print(s.getaddrinfo(sys.argv[1],443,'
            's.AF_INET,s.SOCK_STREAM)[0][4][0])')
    rc,value=command([sys.executable,'-ISB','-c',script,host],3)
    if rc:
        _nss.cause='timeout' if rc==124 else 'nss' if rc==1 else 'resolver'
        return None if rc in (1,124) else ''
    return str(ipaddress.IPv4Address(value.strip()))

def neighbour(gateway,run=command):
    """arp -an delegates to netstat -np -f inet on illumos. U = unresolved."""
    rc,table=run(['/usr/sbin/arp','-an'],2)
    if rc or not gateway:
        return 'unknown'
    rows=[r.split() for r in table.splitlines() if r.split()[:2]==[LINK,gateway]]
    if not rows:
        return 'absent'
    if len(rows)!=1:
        return 'ambiguous'
    cols=rows[0]
    if len(cols)==3 and cols[2].strip('()').lower()=='incomplete':
        return 'incomplete'
    if len(cols)<4 or cols[2]!='255.255.255.255':
        return 'unknown'
    flags=cols[3] if ':' not in cols[3] else ''
    if flags=='U':
        return 'incomplete'
    if flags and any(c in flags for c in 'SPALMdDU'):
        return 'protected'
    return 'resolved' if ':' in cols[-1] else 'unknown'

def remaining(s,limit):
    if cancelled(s):
        raise Unbound()
    if '_end' not in s:
        return limit
    left=s['_end']-time.monotonic()
    if left<=0:
        raise TimeoutError()
    return min(limit,left)

def outcome(s,host,fn):
    try:
        remaining(s,1)
        value=fn()
        remaining(s,1)
        return value
    except TimeoutError:
        return 'timeout'
    except Unbound:
        return 'cancelled' if cancelled(s) else 'unbound'
    except (OSError,ValueError,KeyError,IndexError):
        return 'unknown'

def ordinary(s,host,resolvers,d):
    _nss.cause=None
    remaining(s,1)
    if s.get('resolver_id') and s['resolver_id']!=resolver_id():
        raise Unbound()
    ip=system(host)
    if not ip:
        d[s['_slot']+'_error']=_nss.cause or ('nss' if ip is None else 'resolver')
        return 'dns_down' if ip is None else 'unknown'
    d['nss_ok']+=1
    remaining(s,1)
    path=route(ip)
    if path!='iwx':
        d[s['_slot']+'_error']='web_route'
        return path
    d['path_ok']+=1
    bound=resolve(s,host,resolvers)
    if not bound:
        d.setdefault(s['_slot']+'_error','direct_dns')
        return 'dns_down'
    d['direct_ok']+=1
    if not ipaddress.IPv4Address(bound).is_global:
        return 'portal_possible'
    remaining(s,1)
    value=tls(s,host,ip)
    if value!='internet':
        d.setdefault(s['_slot']+'_error','https')
    return value

def desktop(s,resolvers,d):
    # A web success is mandatory. A second, independently named endpoint
    # must also succeed. Never let a successful 204 replace an ordinary GET.
    web=[]
    for slot,host in (('primary_web',WEB),('backup_web',BACKUP)):
        if cancelled(s):
            raise Unbound()
        sub=dict(s,_slot=slot)
        if slot=='primary_web':
            # Leave a separate slice for the second site's NSS, DNS and TLS.
            sub['_end']=min(s['_end']-5,time.monotonic()+7.5)
        value=outcome(sub,host,lambda:ordinary(sub,host,resolvers,d))
        d[slot]=value
        web.append(value)
        if value=='internet' and d['service_ok']:
            break
        if value in ('other_route','unbound','cancelled'):
            break
    d['web_ok']=web.count('internet')
    states=set(web)
    if 'other_route' in states:
        return 'other_route'
    if d['web_ok'] and d['web_ok']+d['service_ok']>=2:
        return 'internet'
    if 'tls_error' in states:
        return 'tls_error'
    if 'portal_possible' in states:
        return 'portal_possible'
    if states=={'dns_down'}:
        return 'dns_down'
    if states=={'unreachable'} and not d['service_ok']:
        return 'unreachable'
    if 'unknown' in states or 'unbound' in states or 'timeout' in states:
        return 'unknown'
    return 'partial'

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

def packets():
    rc,text=command(['/usr/bin/kstat','-p','link:0:iwx0:*','iwx:0:iwx0:*'],1)
    if rc:
        return {}
    values={}
    for line in text.splitlines():
        p=line.split()
        if len(p)==2 and p[1].isdigit() and len(p[1])<=20:
            values[p[0]]=int(p[1])
    out={}
    for name in ('ipackets','opackets','ierrors','oerrors','rbytes','obytes'):
        for prefix in ('link:0:iwx0:','iwx:0:iwx0:'):
            key=prefix+name
            if key+'64' in values:
                key+='64'
            if key in values:
                out[name]=(key,values[key])
                break
    return out

def deltas(before,after):
    return {'delta_'+k:v-before[k][1] for k,(source,v) in after.items()
            if k in before and before[k][0]==source and v>=before[k][1]}

def check(s):
    if not usable(s) or s.get('tentative') or s.get('managed'):
        return dict(probe='offline')
    if sys.platform!='sunos5':
        return dict(probe='unknown')
    resolvers=servers()
    if s.get('dns_id') and hashlib.sha256(json.dumps(resolvers).encode()).hexdigest()!=s['dns_id']:
        return dict(probe='unknown',reason='stale')
    if s.get('resolver_id') and s['resolver_id']!=resolver_id():
        return dict(probe='unknown',reason='stale')
    offered=s.get('lease_dns',[]) if s.get('ack_match') else []
    # Per-target limits reserve time for ordinary HTTPS after slow 204s.
    d=dict(nss_ok=0,web_ok=0,path_ok=0,direct_ok=0,service_ok=0,
           first='skipped',last='skipped',primary_web='skipped',backup_web='skipped',
           count=0,lease_dns_ok=None)
    s=dict(s,_end=time.monotonic()+22,_detail=d)
    before=packets() if s.get('ack_id') else {}
    def finish(result,reason):
        if cancelled(s) or s.get('resolver_id') and s['resolver_id']!=resolver_id():
            return dict(probe='unknown',reason='stale')
        if before:
            d.update(deltas(before,packets()))
        tests=[d[k] for k in ('first','last','primary_web','backup_web')]
        for k in ('first','last','primary_web','backup_web'):
            if d[k] in ('unknown','timeout','unbound'):
                d.setdefault(k+'_error',d[k])
        passed=tests.count('internet')
        n=4-tests.count('skipped')
        d.update(probe=result,reason=reason,attempted=n,passed=passed,failed=n-passed,not_run=4-n,probe_skipped=4-n)
        return d
    if not resolvers:
        return finish('unknown','no_resolver')
    try:
        for ns in resolvers:
            remaining(s,1)
            path=route(ns)
            if path!='iwx':
                return finish(path,'dns_route')
        d['gw_path']=route(s['gateway'])
        if d['gw_path']!='iwx':
            return finish(d['gw_path'],'gateway_route')
        for slot,host in zip(('first','last'),HOSTS):
            if cancelled(s):
                raise Unbound()
            sub=dict(s,_slot=slot,_end=min(s['_end'],time.monotonic()+4))
            d[slot]=outcome(sub,host,lambda:one(sub,host,resolvers))
            d['count']+=1
            if d[slot]=='other_route':
                d[slot+'_error']='service_route'
        pair=(d['first'],d['last'])
        d['service_ok']=pair.count('internet')
        result=desktop(s,resolvers,d)
        if cancelled(s):
            raise Unbound()
        if result!='internet' and result!='other_route':
            if 'other_route' in pair:
                result='other_route'
            elif 'portal_possible' in pair and not d['web_ok']:
                result='portal_possible'
            elif 'tls_error' in pair and result not in ('portal_possible','dns_down'):
                result='tls_error'
            elif result=='unreachable' and pair!=('unreachable','unreachable'):
                result='partial' if d['service_ok'] else 'unknown'
        d['neighbour']=neighbour(s['gateway'],command)
        if (result in ('dns_down','unreachable','partial','unknown') and
                d['neighbour']=='incomplete' and not d['web_ok'] and d['gw_path']=='iwx'
                and not any(d[k] in ('unbound','cancelled') or d.get(k+'_error')=='web_route'
                            for k in ('first','last','primary_web','backup_web'))):
            result='gateway_down'
        if result=='dns_down' and offered and not s.get('dns_match'):
            if all(route(addr)=='iwx' for addr in offered):
                d['lease_dns_ok']=bool(resolve(dict(s,_slot='lease_dns'),HOSTS[0],offered))
        if (result not in ('internet','gateway_down','other_route') and
                s['net'][2]=='none' and s.get('port_valid')):
            points=0
            for host in HOSTS:
                remaining(s,1)
                try:
                    points+=intercept(dict(s,_slot='portal'),host,offered if d['lease_dns_ok'] else resolvers)
                except (Unbound,OSError,ValueError):
                    continue
                if points>=2:
                    result='portal'
                    break
        remaining(s,1)
        return finish(result,'verified' if result=='internet' else
                      'gateway' if result=='gateway_down' else 'desktop')
    except TimeoutError:
        return finish('unknown','timeout')
    except (Unbound,OSError,ValueError,KeyError):
        return finish('unknown','exception')

def identity(s):
    return tuple(s.get('net') or []),s.get('address'),s.get('gateway'),s.get('lease_id'),\
        s.get('epoch'),s.get('started_ns'),s.get('fw_faults'),s.get('route_id'),s.get('port_valid'),s.get('resolver_id'),s.get('dns_id'),s.get('offered_dns_id'),s.get('ack_id'),tuple(s.get('gateways',())),s.get('firmware'),s.get('fw_version'),s.get('stops'),s.get('primary'),s.get('fw_dead'),s.get('fw_hold'),s.get('fw_burst'),s.get('fault_cmd'),s.get('fw'),s.get('fw_file')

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
        self.details={}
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
            self.details={}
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
            item=self.out.get_nowait()
            ticket,r,start=item[:3]
            end=item[3] if len(item)>3 else now
            self.busy=False
            if ticket==self.ticket and key and start<=end<=now and end-start<=30 and now-end<=MAX_AGE:
                self.last=end
                self.details=r.copy()
                self.status=r['probe']
                dns=(self.status=='dns_down' and r.get('count')==len(HOSTS)
                     and r.get('first')==r.get('last')=='dns_down')
                if self.status=='unreachable' or dns:
                    if self.error_kind!=self.status:
                        self.failures=0
                    self.error_kind=self.status
                    if not self.failures:
                        self.first=end
                    self.failures+=1
                    if self.failures<3 and not dns:
                        self.status='temporary'
                else:
                    self.failures=0
                    self.first=None
                self.due=end+(ONLINE_INTERVAL if self.status=='internet' else PORTAL_INTERVAL if self.status=='portal' else RETRY_INTERVAL)
                log('probe',state=s,ms=int((end-start)*1000),delivery_ms=int((now-end)*1000),
                    measure_start_ms=int(start*1000),measure_end_ms=int(end*1000),ticket=ticket,phase=self.status,
                    attempt=self.failures,**r)
            elif ticket==self.ticket and key:
                self.reset(key)
        except queue.Empty:
            pass
        if key and not self.busy and now>=self.due:
            self.busy=True
            self.details={}
            self.status='checking'
            def job(snapshot,ticket):
                started=self.clock()
                try:
                    r=self.probe(snapshot)
                except Exception:
                    r=dict(probe='unknown',reason='exception')
                self.out.put_nowait((ticket,r,started,self.clock()))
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
