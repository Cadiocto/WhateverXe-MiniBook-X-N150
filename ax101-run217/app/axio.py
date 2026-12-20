"""AX101 RUN216. Absolute tools, fixed targets, no unfiltered command output in logs."""
import contextvars
import hashlib
import ipaddress
import json
import os
import re
import subprocess
import time

V = '1.4.20 RUN217-RC5-TL74'
LINK = 'iwx0'
HELPER = '/usr/local/libexec/ax101-wifi-priv'
DL = '/usr/sbin/dladm'
IP = '/usr/sbin/ipadm'
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C', 'HOME': '/'}
LEASE = {'BOUND','RENEWING','REBINDING'}
PENDING = {'INIT','INIT_REBOOT','PRE_BOUND','SELECTING','REQUESTING','ADOPTING'}

# Only read-only helper operations set this, scoped to one request.
observation_cancel=contextvars.ContextVar('observation_cancel',default=None)

def command(args, seconds=3, stdin=None, *, detail=None):
    cancelled=observation_cancel.get()
    if cancelled and cancelled():
        raise InterruptedError('observation cancelled')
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
    obj=kind=form='missing'
    raw=''
    current=persistent=None
    for line in addr.splitlines():
        v=fields(line)
        if not v and line.startswith(LINK+'/'):
            config=form='conflict'
            continue
        if not v or not v[0].startswith(LINK+'/'):
            continue
        if len(v) not in (4,6):
            config=form='conflict'
            continue
        if v[0]!=LINK+'/v4':
            # Ignore a demonstrably IPv6 address only. A second unnamed
            # or malformed IPv4 LIF cannot be a vacant DHCP port.
            try:
                ipaddress.IPv6Interface(v[3])
            except ValueError:
                config='conflict'
            continue
        kind=v[1] if v[1] in ('dhcp','static') else 'unknown'
        obj=v[2].lower()
        if obj not in ('ok','down','inaccessible','tentative','duplicate','disabled'):
            obj='unknown'
        raw=v[3]
        if len(v)==6:
            current,persistent=v[4:]
            if not (re.fullmatch(r'[U-][u-][p-][t-][d-]',current)
                    and re.fullmatch(r'[U-][p-][d-]',persistent)):
                config='conflict'

        form='empty'
        # ipadm.c SA_ADDR prints STR_UNKNOWN_VAL for DHCP INADDR_ANY.
        if raw=='?' and kind=='dhcp':
            form='unspecified'
        elif raw:
            try:
                if not re.fullmatch(r'[0-9.]+(?:/[0-9]{1,2})?',raw):
                    raise ValueError()
                ip=ipaddress.IPv4Interface(raw)
                if not ip.ip.is_unspecified and not valid_ip(raw):
                    raise ValueError()
                form=('zero' if ip.ip.is_unspecified else 'address')+('_prefix' if '/' in raw else '')
            except ValueError:
                form='invalid'
        config=kind if config=='missing' else 'conflict'
        if obj=='disabled' and config=='dhcp':
            config='disabled'
        if (obj in ('duplicate','unknown') or kind=='unknown' or form=='invalid'):
            config='conflict'
        active=obj=='ok' and valid_ip(raw)
        if active:
            subnet=ipaddress.IPv4Interface(raw)
            address=str(subnet.ip)
        tentative=obj=='tentative'
    sent=recv=bad=-1
    primary=False
    client_busy=client_unsafe=False
    rows=0
    lease='UNKNOWN'
    for l in dhcp.splitlines():
        v=l.split()
        if v and v[0]==LINK:
            if len(v)<2:
                rows+=1
                client_unsafe=True
                continue
            rows+=1
            client_busy='[BUSY]' in v[5:]
            client_unsafe=rows!=1 or len(v[5:])!=len(set(v[5:])) or any(x not in ('[PRIMARY]','[BUSY]') for x in v[5:])
            lease=v[1] if v[1] in LEASE|PENDING|{'INFORM_SENT','DECLINING','RELEASING','INFORMATION'} else 'UNKNOWN'
            if len(v)>=5 and all(re.fullmatch('[0-9]{1,10}',x) for x in v[2:5]):
                sent,recv,bad=map(int,v[2:5])
                primary='[PRIMARY]' in v[5:]
                client_unsafe|=max(sent,recv,bad)>=2**32
            else:
                client_unsafe=True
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
                tentative=tentative,lease=lease,lease_id=lease_id,
                object_state=obj,object_kind=kind,addr_form=form,
                object_name=LINK+'/v4' if kind!='missing' else None,
                object_current=current,object_persistent=persistent,
                object_id=hashlib.sha256(raw.encode()).hexdigest(),gateway=gw,
                client_busy=client_busy,client_unsafe=client_unsafe,dhcp_sent=sent,dhcp_recv=recv,dhcp_bad=bad,primary=primary,onlink=onlink,gateways=sorted(gateways),
                route_id=hashlib.sha256(json.dumps(sorted(paths)).encode()).hexdigest(),
                route=bool(gw),other_default=other_default,managed=mgr!='disabled',channel=channel,freq=freq)

def response_evidence(s):
    # illumos request.c accept_v4_acknak counts rejected replies in RECV.
    # A positive margin is necessary but never proves the current ACK.
    sent,recv,bad=(s.get('dhcp_sent'),s.get('dhcp_recv'),s.get('dhcp_bad',0))
    return (all(type(v) is int and 0<=v<2**32 for v in (sent,recv,bad))
            and sent>0 and recv>bad)

def first_port(s):
    return (s.get('epoch')==0 and s.get('started_ns')==0
            and not s.get('net') and s.get('port_valid') is False)

def read_gap(s):
    """Retry only missing observations. Positive exclusions take priority."""
    rc=s.get('rcs',{})
    if (s.get('managed') and not rc.get('nwam') or s.get('duplicate_flag')
            or s.get('config') in ('static','disabled','conflict') or s.get('client_unsafe')
            or s.get('fw_dead') or s.get('fw_hold') or s.get('other_default')
            or s.get('leaving') or (s.get('survey') or {}).get('disabled')):
        return False
    return (not s.get('present') or s.get('abi') is False or s.get('config')=='unknown'
            or any(rc.get(k) for k in ('wifi','routes','meta','addr','nwam'))
            or rc.get('dhcp',0) not in (0,2) or 'client_attached' in s and s['client_attached'] is None
            or rc.get('dhcp')==0 and s.get('agent_id')=='')

def ip_issue(s):
    if s.get('duplicate_flag') or s.get('object_state')=='duplicate':
        return 'duplicate'
    if s.get('config')=='static':
        return 'static'
    if s.get('config')=='disabled':
        return 'object_disabled'
    if s.get('config')=='conflict':
        return 'address_conflict'
    if s.get('partial_read') or s.get('config')=='unknown':
        return 'observation_failed'
    return None

def radio_allowed(s):
    # A power request is independent of permission to control a client.
    # Keep explicit foreign, duplicate and unobserved configurations closed.
    return bool(s.get('present') and s.get('abi',True) and not s.get('managed')
                and not s.get('duplicate_flag') and s.get('config') in ('dhcp','missing','disabled')
                and ('epoch' not in s or s.get('survey') and not s.get('leaving')
                     and ('port_valid' not in s or s['port_valid'] is bool(s.get('net')))))

def admission(s):
    """Radio admission only. Never grants authority to modify DHCP."""
    if s.get('managed'):
        return 'unavailable' if s.get('rcs',{}).get('nwam') else 'managed'
    if s.get('config')=='disabled':
        return 'object_disabled'
    if s.get('config')=='unknown':
        return 'unavailable'
    if s.get('config') not in ('dhcp','missing'):
        return 'conflict'
    if not s.get('present') or not s.get('abi'):
        return 'unavailable'
    if not first_port(s):
        return 'existing'
    if any(s.get(k) for k in ('fw_hold','fw_dead','checking_radio','leaving','published',
            'link_seen','ip','address','gateway','gateways','route','other_default','ack_id',
            'tentative','client_unsafe','client_busy','duplicate_flag')):
        return 'client_busy' if s.get('client_busy') else 'client_unknown'
    rc=s.get('rcs',{}).get('dhcp')
    if rc==2 and s.get('client_attached',False) is False and s.get('lease')=='UNKNOWN':
        return 'vacant' if s.get('addr_form') not in ('address','address_prefix') else 'client_unknown'
    if (rc!=0 or s['config']!='dhcp' or s.get('object_state') not in ('down','inaccessible')
            or s.get('client_attached') is not True or not s.get('agent_id')
            or type(s.get('dhcp_sent')) is not int or not 0<=s['dhcp_sent']<2**32
            or type(s.get('dhcp_recv')) is not int or type(s.get('dhcp_bad')) is not int
            or not s['dhcp_recv']==s['dhcp_bad']==0 or read_gap(s)):
        return 'client_unknown'
    if s.get('lease') in ('INIT_REBOOT','SELECTING'):
        return 'boot_wait'
    # Cold cached address awaiting carrier. Only the radio and observation
    # handoff are eligible. No current-lease or mutation right at this point.
    cached=(s.get('lease')=='PRE_BOUND' and s['object_state']=='inaccessible'
            and s.get('object_kind')=='dhcp' and s.get('object_name')==LINK+'/v4'
            and s.get('addr_form') in ('address','address_prefix')
            and s.get('dhcp_sent')>0 and s.get('carrier') is False
            and s.get('interface_up') is True and s.get('duplicate_flag') is False
            and s.get('object_current')=='U----' and s.get('object_persistent')=='U--'
            and s.get('survey') and not s['survey'].get('disabled')
            and not s.get('partial_read') and not s.get('associated'))
    return 'boot_wait' if cached else 'client_unknown'

def boot_key(s):
    # Compare observations in memory only. Do not send raw LIF or agent
    # identifiers to the journal. Ordinary DHCP retransmits are harmless.
    keys=('object_id','object_state','object_current','object_persistent','object_name',
          'config','client_attached','carrier','agent_id',
          'lease','primary','route_id','fw_file','fw_faults','stops','epoch','started_ns')
    return hashlib.sha256(json.dumps([admission(s)]+[s.get(k) for k in keys]).encode()).hexdigest()

def snapshot(run=command):
    q=[
        ('wifi',[DL,'show-wifi','-p','-o','LINK,STATUS,ESSID,BSSID,SEC,STRENGTH,SPEED',LINK]),
        ('addr',[IP,'show-addr','-p','-o','ADDROBJ,TYPE,STATE,ADDR,CURRENT,PERSISTENT']),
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
    if codes['addr'] or codes['routes'] and state['config'] in ('dhcp','missing'):
        state['config']='unknown'
    state['rcs']=codes
    return state

def usable(s):
    return bool(not s.get('managed') and not s.get('duplicate_flag') and not s.get('partial_read') and
                s.get('port_valid',True) and not s.get('fw_dead') and not s.get('fw_hold') and s.get('abi',True) and not s.get('checking_radio') and not s.get('unconfirmed') and s.get('present') and s.get('net') and s['ip'] and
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
