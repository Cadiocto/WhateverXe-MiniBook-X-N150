"""AX101 RUN216. Absolute tools, fixed targets, no unfiltered command output in logs."""
import hashlib
import ipaddress
import json
import os
import re
import subprocess
import time

V = '1.4.14 RUN217-RC5-TL60'
LINK = 'iwx0'
HELPER = '/usr/local/libexec/ax101-wifi-priv'
DL = '/usr/sbin/dladm'
IP = '/usr/sbin/ipadm'
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C', 'HOME': '/'}
LEASE = {'BOUND','RENEWING','REBINDING'}
PENDING = {'INIT','INIT_REBOOT','PRE_BOUND','SELECTING','REQUESTING','ADOPTING'}

def command(args, seconds=3, stdin=None, *, detail=None):
    if detail is None:
        detail={}
    try:
        p = subprocess.run(args, input=stdin or b'', stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, env=ENV, timeout=seconds,
                           cwd='/', close_fds=True)
        detail['reason']='exit' if p.returncode else 'ok'
        return p.returncode, p.stdout[:131072].decode('utf-8','replace')
    except subprocess.TimeoutExpired:
        detail.update(reason='timeout')
        return 124, ''
    except PermissionError as e:
        detail.update(reason='permission',errno=e.errno)
        return 126, ''
    except OSError as e:
        detail.update(reason='missing' if isinstance(e,FileNotFoundError) else 'exception',errno=e.errno)
        return 127, ''

def fields(line):
    row = ['']
    escaped = False
    for ch in line:
        if escaped:
            row[-1] += ch
            escaped = False
        elif ch == '\\':
            escaped = True
        elif ch == ':':
            row.append('')
        else:
            row[-1] += ch
    return [] if escaped else row

def bssid(s):
    if not isinstance(s,str) or not re.fullmatch(r'(?:[\da-fA-F]{1,2}:){5}[\da-fA-F]{1,2}',s,re.ASCII):
        raise ValueError('bssid')
    out = ':'.join(v.lower().zfill(2) for v in s.split(':'))
    if int(out[:2],16)&1 or out=='00:00:00:00:00:00':
        raise ValueError('unicast')
    return out

def target(ssid,ap,sec):
    if (not isinstance(ssid,str) or not 1<=len(ssid.encode())<=32
            or any(ord(c)<32 or c in '\x7f\ufffd' for c in ssid)
            or sec not in ('wpa','none')):
        raise ValueError('network')
    return [ssid,bssid(ap),sec]

def networks(text):
    aps = {}
    for line in text.splitlines():
        try:
            row=fields(line)
            if len(row) not in (6,7):
                continue
            link,ssid,ap,security,signal,speed = row[:6]
            mode=row[6] if len(row)==7 else ''
            if link==LINK:
                sec=security.lower()
                key=target(ssid,ap,'none')
                key[2]=sec if sec in ('none','wpa','wep') else 'unknown'
                # dladm formats both HT subtypes as 'n'. No band in that case.
                band={'a':5,'b':2,'g':2}.get(mode)
                aps[tuple(key)] = dict(net=key,signal=signal,speed=speed,band=band)
        except ValueError:
            continue
    return list(aps.values())

def valid_ip(value):
    try:
        ip=ipaddress.IPv4Interface(value).ip
        return not (ip.is_loopback or ip.is_unspecified or ip.is_link_local
                    or ip.is_multicast or ip.is_reserved)
    except ValueError:
        return False

def decode(wifi,addr,dhcp,routes,nwam,meta=''):
    r=fields(wifi.rstrip('\n'))
    known=len(r)==7 and r[0]==LINK and r[1] in ('connected','disconnected')
    net=None
    if known and r[1]=='connected':
        try:
            net=target(r[2],r[3],r[4].lower())
        except ValueError:
            known=False
    subnet=None
    config='missing'
    active=False
    address=''
    tentative=False
    for line in addr.splitlines():
        v=fields(line)
        if len(v)!=4 or not v[0].startswith(LINK+'/'):
            continue
        if v[0]!=LINK+'/v4':
            if ':' not in v[3] and v[1] in ('dhcp','static'):
                config='conflict'
            continue
        config=v[1] if config=='missing' else 'conflict'
        if v[2].lower() in ('duplicate','dup','inaccessible'):
            config='conflict'
        active=v[2]=='ok' and valid_ip(v[3])
        if active:
            subnet=ipaddress.IPv4Interface(v[3])
            address=str(subnet.ip)
        tentative=v[2].lower()=='tentative'
    sent=recv=bad=-1
    primary=False
    client_busy=client_unsafe=False
    rows=0
    lease='UNKNOWN'
    for l in dhcp.splitlines():
        v=l.split()
        if len(v)>=2 and v[0]==LINK:
            rows+=1
            client_busy='[BUSY]' in v[5:]
            client_unsafe=rows!=1 or any(x not in ('[PRIMARY]','[BUSY]') for x in v[5:])
            lease=v[1] if v[1] in LEASE|PENDING|{'INFORM_SENT','DECLINING','RELEASING','INFORMATION'} else 'UNKNOWN'
            if len(v)>=5 and all(re.fullmatch('[0-9]{1,10}',x) for x in v[2:5]):
                sent,recv,bad=map(int,v[2:5])
                primary='[PRIMARY]' in v[5:]
    gateways=set()
    gw=''
    paths=set()
    other_default=False
    for l in routes.splitlines():
        # Use the route prefix, gateway, flags and interface. The use and
        # reference counters change on every lookup and are not identity.
        f=l.split()
        if len(f)>=4 and 'U' in f[2] and (f[0]=='default' or re.match(r'^\d',f[0])):
            paths.add((f[0],f[1],f[2],f[-1] if not f[-1].isdigit() else ''))
        v=l.split()
        if len(v)>=4 and v[0] in ('default','0.0.0.0') and v[-1]!=LINK and 'U' in v[2]:
            other_default=True
        if (len(v)>=4 and v[0] in ('default','0.0.0.0') and v[-1]==LINK
                and 'U' in v[2] and valid_ip(v[1])):
            gw=str(ipaddress.IPv4Interface(v[1]).ip)
            gateways.add(gw)
    onlink=bool(gateways and subnet and all(subnet.ip!=ipaddress.IPv4Address(hop)
                and (subnet.network.prefixlen==32 or ipaddress.IPv4Address(hop) in subnet.network)
                for hop in gateways))
    mgr=nwam.strip()
    meta=meta.strip()
    wifi_seen=known
    abi=False
    running=None
    channel=freq=0
    if re.fullmatch('[01]-[01]-[0-9]{1,3}-[0-9]{1,5}',meta):
        running,port,channel,freq=map(int,meta.split('-'))
        abi=bool(port)==bool(net) and (not port or bool(running)) and channel<=255 and freq<=65535
    # "present" means a coherent RUN216 sample, not mere PCI presence.
    # Preserve read-only evidence of a working association during degradation.
    known=known and abi
    lease_id=hashlib.sha256(dhcp.partition('=')[2].strip().encode()).hexdigest() if '=' in dhcp else ''
    return dict(present=known,running=bool(running) if abi else None,
                signal=r[5] if known and net else '',wifi_seen=wifi_seen,abi=abi,link_seen=bool(net),net=net if known else None,ip=active,address=address,config=config,
                tentative=tentative,lease=lease,lease_id=lease_id,gateway=gw,
                client_busy=client_busy,client_unsafe=client_unsafe,dhcp_sent=sent,dhcp_recv=recv,dhcp_bad=bad,primary=primary,onlink=onlink,gateways=sorted(gateways),
                route_id=hashlib.sha256(json.dumps(sorted(paths)).encode()).hexdigest(),
                route=bool(gw),other_default=other_default,managed=mgr!='disabled',channel=channel,freq=freq)

def snapshot(run=command):
    q=[
        ('wifi',[DL,'show-wifi','-p','-o','LINK,STATUS,ESSID,BSSID,SEC,STRENGTH,SPEED',LINK]),
        ('addr',[IP,'show-addr','-p','-o','ADDROBJ,TYPE,STATE,ADDR']),
        ('dhcp',['/usr/sbin/ifconfig',LINK,'dhcp','status']),
        ('routes',['/usr/bin/netstat','-rn','-f','inet']),
        ('nwam',['/usr/bin/svcs','-H','-o','state','svc:/network/physical:nwam']),
        ('meta',[DL,'show-linkprop','-c','-o','VALUE','-p','_ax216_state',LINK])]
    codes={}
    vals={}
    for name,args in q:
        rc,out=run(args,1.5)
        codes[name]=rc
        vals[name]=out if not rc else ''
    state=decode(**vals)
    if codes['addr'] or codes['routes']:
        state['config']='unknown'
    state['rcs']=codes
    return state

def usable(s):
    return bool(s.get('port_valid',True) and not s.get('fw_dead') and not s.get('fw_hold') and s.get('abi',True) and not s.get('checking_radio') and not s.get('unconfirmed') and s.get('present') and s.get('net') and s['ip'] and
                s['route'] and ('epoch' not in s or (s.get('onlink') and s.get('ack_match') is True)) and s['config']=='dhcp' and s['lease'] in LEASE)

def access(s,run=command):
    if run is command:
        from reach import check
        return check(s)
    # Backward-compatible transport for injected RC3 diagnostic transcripts.
    # No shell command is constructed from those transcripts.
    if not usable(s):
        return {'probe':'offline'}
    lan=run(['gateway'],3)[0]
    dns,hosts=run(['dns'],4)
    ip=next((x.split()[0] for x in hosts.splitlines() if x.split() and valid_ip(x.split()[0])),None)
    result={'lan_rc':lan,'dns_rc':dns,'probe':'unknown'}
    if dns or not ip:
        return result
    rc,out=run(['/usr/sbin/route','-n','get',ip],2)
    if rc or not re.search(r'(?m)^\s*interface:\s+iwx0\s*$',out):
        result['probe']='other_route'
        return result
    rc,out=run(['https'],6)
    result.update(https_rc=rc,probe=('internet' if rc==0 and out=='200' else
                 'portal_possible' if not rc and out in ('301','302','303','307','308','511') else 'unknown'))
    return result
