#!/usr/bin/python3 -I
"""Fixed-operation AX101 RBAC endpoint. No command, user paths or code from clients."""
import sys
import stat
import hashlib
import ipaddress
sys.dont_write_bytecode=True
if __name__=='__main__':
    sys.path.insert(0,'/usr/local/lib/ax101')
import time
import ctypes as c
import fcntl
import json
import os
import re
import resource
from axio import read_gap, radio_allowed, response_evidence, first_port, admission, boot_key, command, snapshot as base_snapshot, networks, target, usable, DL, IP, LINK, ENV, PENDING

def setprop(name,value):
    # libdllink.h. Active only. PMK never appears in argv or the environment.
    lib=c.CDLL('libdladm.so.1')
    handle=c.c_void_p()
    link=c.c_uint32()
    lib.dladm_open.argtypes=[c.POINTER(c.c_void_p)]
    lib.dladm_name2info.argtypes=[c.c_void_p,c.c_char_p,c.POINTER(c.c_uint32),
                                 c.c_void_p,c.c_void_p,c.c_void_p]
    lib.dladm_set_linkprop.argtypes=[c.c_void_p,c.c_uint32,c.c_char_p,
                                    c.POINTER(c.c_char_p),c.c_uint,c.c_uint]
    lib.dladm_close.argtypes=[c.c_void_p]
    lib.dladm_close.restype=None
    if lib.dladm_open(c.byref(handle)):
        return 4
    buf=c.create_string_buffer(value)
    try:
        if lib.dladm_name2info(handle,b'iwx0',c.byref(link),None,None,None):
            return 5
        v=(c.c_char_p*1)(c.cast(buf,c.c_char_p))
        return int(lib.dladm_set_linkprop(handle,link,name,v,1,1))
    finally:
        c.memset(buf,0,c.sizeof(buf))
        lib.dladm_close(handle)

def ack_fields(s,run,resolvers):
    """Read the per-interface DHCPv4 ACK via the local agent, never the default PIF.
    A DHCP transaction can turn over while reading its fields. Bracket by Xid.
    No packet dump, server IP or raw transaction id enters the journal.
    """
    def get(name):
        rc,value=run(['/sbin/dhcpinfo','-i',LINK,name],0.8)
        if rc:
            raise OSError(rc,'dhcpinfo')
        return value.split()
    def ips(name):
        return [str(ipaddress.IPv4Address(x)) for x in get(name)]
    out=dict(ack_match=False,ack_rc=0)
    try:
        start=get('Xid')
        addr=ips('Yiaddr')
        routers=ips('Router')
        # Match bound.c and dhcp_inittab.c decode_route. RFC3442 option
        # 121 supersedes Router, including when no /0 is supplied.
        routes=get('ClasslessRoute')
        if routes:
            routers=[]
            for item in ''.join(routes).split(','):
                prefix,hop=item.split(':')
                subnet=ipaddress.IPv4Network(prefix)
                nexthop=str(ipaddress.IPv4Address(hop))
                if subnet.prefixlen==0:
                    routers.append(nexthop)
        dns=ips('DNSserv')
        if not start or len(start)!=1 or not re.fullmatch('[0-9]{1,10}',start[0]) or start!=get('Xid'):
            raise ValueError()
        current=set(s.get('gateways') or [s['gateway']])
        out.update(ack_address_match=addr==[s['address']],ack_match=addr==[s['address']] and bool(current) and
                   current.issubset(routers),classless=bool(routes),
                   ack_router=bool(routers),dns_supplied=bool(dns),
                   ack_id=hashlib.sha256(start[0].encode()).hexdigest(),
                   offered_dns_id=hashlib.sha256(json.dumps(dns).encode()).hexdigest())
        if dns:
            out['dns_match']=bool(set(dns).intersection(resolvers))
            out['system_dns_count']=len(resolvers)
            out['lease_dns_count']=len(dns)
            if out['ack_match']:
                from axio import valid_ip
                out['lease_dns']=[ip for ip in dns if valid_ip(ip)][:2]
    except OSError as exc:
        out['ack_rc']=exc.errno or 125
    except (ValueError,TypeError):
        out['ack_rc']=125
    return out

def interface_flags(run):
    # ifconfig dhcp status returns 2 on several unrelated failures. Use
    # the separate IPv4 IFF_DHCPRUNNING observation before a retirement.
    rc,lines=run(['/usr/sbin/ifconfig',LINK,'inet'],1.5)
    flags=re.findall(r'(?m)^iwx0:\s+flags=[0-9a-fA-F]+<([^>\n]+)>',lines)
    if not rc and len(flags)==1:
        labels=flags[0].split(',')
        return dict(client_attached='DHCP' in labels,carrier='RUNNING' in labels,
                    interface_up='UP' in labels,duplicate_flag='DUPLICATE' in labels)
    return dict(client_attached=None)

def running_flag(run):
    return interface_flags(run)['client_attached']

def snapshot(run=command):
    # Revalidate the active driver at each privileged entry, including
    # foreground scans, even when a caller bypasses the GUI status poll.
    native=run is command and sys.platform=='sunos5'
    if native:
        try:
            from survey import health,admission,fault
            before=health()
        except (OSError,ValueError,AttributeError):
            before=None
    state=base_snapshot(run)
    if native and not state.get('abi') and before:
        # Keep negative evidence even if dladm and linkprop straddled RUN.
        # This is not a coherent port and cannot authorize any mutation.
        for key in ('epoch','started_ns','stops','fw_faults','fw_hold','fw_dead'):
            if key in before:
                state[key]=before[key]
        if state['rcs']['dhcp']==0:
            state['agent_id']=agent_id()
    if state.get('abi'):
        try:
            from survey import meta
            state['survey']=meta()
            if native:
                from reach import servers,resolver_id
                # The driver reports faults and restarts, not its loaded
                # image digest. Track replacement of the pinned file too.
                try:
                    fs=os.stat('/kernel/firmware/iwx/iwx-so-a0-hr-b0-77',follow_symlinks=False)
                    state['fw_file']='%d-%d-%d-%d'%(fs.st_ino,fs.st_size,fs.st_ctime_ns,fs.st_mtime_ns)
                except OSError:
                    state['fw_file']='unknown'
                state['resolver_id']=resolver_id()
                resolvers=servers()
                state['dns_id']=hashlib.sha256(json.dumps(resolvers).encode()).hexdigest()
                if state['config'] in ('dhcp','disabled','missing'):
                    state.update(interface_flags(run))
                    if state.get('duplicate_flag'):
                        state['config']='conflict'
                if state['rcs']['dhcp']==0:
                    state['agent_id']=agent_id()
                if (state['present'] and state['net'] and state['ip']
                        and state['lease'] in ('BOUND','RENEWING','REBINDING')):
                    state.update(ack_fields(state,run,resolvers))
                state.update(health(io=True))
                state.update(admission())
                state.update(fault())
                if state['port_valid']!=bool(state.get('net')):
                    raise ValueError('port changed')
                h=health()
                state.update(h)
                if (not before or generation(h)!=generation(before) or
                        (state['net'] and (not h['started_ns'] or h['leaving'] or before['leaving']))):
                    raise ValueError('inconsistent epoch')
        except (OSError,ValueError,AttributeError):
            state.update(survey=None,present=False,abi=False)
    return state

def generation(s):
    return [s.get('epoch'),s.get('started_ns')]

IFC=['/usr/sbin/ifconfig',LINK,'dhcp']

def discard_cache():
    # dhcpagent/release.c writes a cached ACK on DROP. START would
    # consume it even after switching ESS. Never follow or edit links.
    directory='/etc/dhcp'
    name=directory+'/iwx0.dhc'
    try:
        d=os.lstat(directory)
        if not stat.S_ISDIR(d.st_mode) or d.st_uid or d.st_mode & 0o022:
            raise PermissionError('directory')
        f=os.lstat(name)
        if not stat.S_ISREG(f.st_mode) or f.st_uid or f.st_nlink!=1 or f.st_mode & 0o022:
            raise PermissionError('file')
        os.unlink(name)
    except FileNotFoundError:
        pass

def stop_client(s,run):
    # If status failed, absence of the agent is not proven. A START on an
    # existing bound handle can fail; never use its old lease as evidence.
    if s.get('rcs',{}).get('dhcp'):
        return 0 if s['rcs']['dhcp']==2 and not s.get('ip') and not s.get('tentative') else 16
    if s.get('lease')=='UNKNOWN':
        return 16
    return run(IFC+['drop','wait','4'],6)[0]

def drained(s,net,gen):
    return (s.get('present') and s.get('abi') and not s.get('managed')
            and s.get('net')==net and s.get('port_valid') is True
            and not (s.get('leaving') or s.get('checking_radio') or s.get('fw_dead')
                     or s.get('fw_hold') or (s.get('survey') or {}).get('disabled'))
            and generation(s)==gen and s.get('started_ns') and not s['ip']
            and not s.get('address') and not s.get('gateways') and not s.get('gateway')
            and not s['tentative'] and not s['route'] and s.get('rcs',{}).get('dhcp')==2
            and s.get('client_attached',False) is False
            and s['config'] in ('missing','dhcp'))

def agent_id():
    # The PID alone is reusable. On illumos the process directory's ctime
    # is u_start, including nanoseconds (prvnops.c, prgetattr).
    rc,value=command(['/usr/bin/pgrep','-x','dhcpagent'],1)
    if rc or not re.fullmatch('[1-9][0-9]{0,9}',value.strip()):
        return ''
    try:
        p=value.strip()
        info=os.stat('/proc/'+p,follow_symlinks=False)
        if stat.S_ISDIR(info.st_mode):
            return hashlib.sha256(('%s:%d:%d'%(p,info.st_ino,info.st_ctime_ns)).encode()).hexdigest()
    except OSError:
        pass
    return ''

# Keep a single random nonce in the root-only helper lock after its two
# reserved bytes. The nonce never enters IPC. A later START supersedes it.
# Direct, unprivileged executions of perform() have process-local scope.
_control=None
_local_nonce=None
_local_pause=None

def client_stamp(s,agent,issue=False):
    global _local_nonce,_local_pause
    if not agent:
        return ''
    if _control is None:
        if issue:
            _local_nonce=os.urandom(32)
            _local_pause=None
        nonce=_local_nonce
    else:
        info=os.fstat(_control)
        if not stat.S_ISREG(info.st_mode) or info.st_uid or info.st_mode&0o077 or info.st_nlink!=1:
            return ''
        if issue:
            os.ftruncate(_control,2)
            if os.pwrite(_control,os.urandom(32),2)!=32:
                return ''
            os.fsync(_control)
        nonce=os.pread(_control,32,2)
    if not nonce or len(nonce)!=32:
        return ''
    import hmac
    fields=[LINK,s['net'],generation(s),s.get('stops'),s.get('fw_faults'),s.get('fw_file'),agent]
    return hmac.digest(nonce,json.dumps(fields).encode(),'sha256').hex()

def boot_ticket(s,net,sent,when,issue=False):
    # Distinct from START. This ticket permits one observation after
    # authorized association. It cannot itself request a DROP or START.
    agent=['boot',s.get('agent_id'),s.get('primary'),sent,when]
    return client_stamp(dict(s,net=net,epoch=0,started_ns=0),agent,issue)

def client_key(s):
    values=[probe_key(s),s['lease'],s['config'],s.get('agent_id'),s.get('dhcp_sent'),
            s.get('dhcp_recv'),s.get('dhcp_bad'),s.get('ack_address_match'),
            s.get('ack_match'),s.get('ip'),s.get('tentative'),s.get('route')]
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()

def controllable(s,allow_open=False,*,boot_silent=False):
    # A missing default route is independent of DHCP ownership. An
    # inconsistent address, ambiguous client, or second manager is not.
    if (not s.get('present') or not s.get('abi') or s.get('managed')
            or s.get('config')!='dhcp' or not s.get('started_ns')
            or s.get('port_valid') is not True or s.get('leaving') or s.get('checking_radio')
            or s.get('fw_hold') or s.get('fw_dead') or (s.get('survey') or {}).get('disabled')
            or s.get('client_attached',True) is not True
            or s.get('client_busy') or s.get('client_unsafe')
            or s.get('rcs',{}).get('dhcp')!=0 or not s.get('net')
            or not (s['net'][2]=='wpa' or allow_open and s['net'][2]=='none')
            or s.get('dhcp_sent',0)<=0 or s.get('dhcp_recv',-1)<0
            or s.get('dhcp_bad',0)<0 or len(s.get('gateways',()))>1):
        return False
    if s['lease']=='BOUND':
        return bool(s.get('ip') and s.get('address') and s.get('ack_id') and
                    s.get('ack_address_match',True) and not s.get('tentative')
                    and (response_evidence(s) or boot_silent))
    if s['lease']=='PRE_BOUND':
        return not s.get('route') and not s.get('gateways')
    return ((s['lease'] in ('SELECTING','REQUESTING') or boot_silent and s['lease']=='INIT_REBOOT') and not s.get('ip')
            and not s.get('address') and not s.get('route') and not s.get('gateways')
            and not s.get('ack_id') and not s.get('tentative'))

def missing_route(s):
    # A default promised by the active ACK is absent. Never override an
    # alternate default (VPN, wired) or correct a different gateway here.
    return (controllable(s) and s['lease']=='BOUND' and s.get('ack_router') is True
            and s.get('ack_address_match') is True and not s.get('ack_rc')
            and not s.get('other_default') and not s.get('route') and not s.get('gateway')
            and not s.get('gateways') and s.get('ack_match') is False)

def detached(s,gen,empty=False,*,pending_flag=False):
    """A distinct guard for the last, now closed, port. Never authorizes START."""
    if (not s.get('present') or not s.get('abi') or s.get('managed') or s.get('net')
            or s.get('port_valid') is not False or not s.get('started_ns') or generation(s)!=gen
            or s.get('leaving') or s.get('checking_radio') or s.get('fw_hold') or s.get('fw_dead')
            or (s.get('survey') or {}).get('disabled') or s.get('client_unsafe')
            or s.get('client_busy') or s.get('config') not in ('dhcp','missing')):
        return False
    if empty:
        return bool(s.get('rcs',{}).get('dhcp')==2 and s.get('client_attached',False) is pending_flag
                    and not any(s.get(k) for k in ('address','ip','gateway','gateways','route','tentative')))
    if (s.get('config')!='dhcp' or s.get('rcs',{}).get('dhcp')!=0
            or s.get('client_attached',True) is not True or not s.get('agent_id','local')
            or s.get('dhcp_sent',0)<=0 or min(s.get('dhcp_recv',-1),s.get('dhcp_bad',0))<0
            or len(s.get('gateways',()))>1):
        return False
    if s['lease'] in ('BOUND','RENEWING','REBINDING','INIT_REBOOT'):
        return not s.get('tentative') and bool(s.get('ip'))==bool(s.get('address'))
    return (s['lease'] in ('SELECTING','REQUESTING','PRE_BOUND') and not s.get('route')
            and not s.get('gateways') and (s['lease']=='PRE_BOUND' or
            not (s.get('ip') or s.get('address') or s.get('tentative'))))

def protected_exit(data):
    # This selector is only a constraint. Both snapshots still require
    # the original START stamp and the very same agent on this interface.
    n=data.get('exit_to')
    try:
        return bool(isinstance(n,list) and len(n)==3 and n[2]=='wpa' and target(*n)==n)
    except (ValueError,TypeError,AttributeError):
        return False

def radio_only(s,gen):
    # DROP completed, no lease or client reported, but IFF_DHCP is
    # still set. This is NOT a vacant port. Only the next radio command
    # can use this observation. START still needs a truly empty new RUN.
    return (s.get('client_attached') is True and not s.get('agent_id')
            and s.get('lease')=='UNKNOWN' and not s.get('ack_id')
            and detached(s,gen,True,pending_flag=True))

def radio_token(s,dest):
    return client_stamp(s,['after-drop',dest,client_key(s)])

def unaddressed(s):
    return (s.get('lease') in ('INIT_REBOOT','SELECTING','REQUESTING','PRE_BOUND')
            and not any(s.get(k) for k in ('ip','address','gateway','gateways','route',
                    'other_default','ack_id','duplicate_flag','published')))

def departure_stamp(s,agent,scope):
    # A port seen twice *during* DAD/BUSY/carrier wait can disappear
    # before the full bind. This tag has no authority on a live port.
    return client_stamp(s,['boot-departure',agent,scope])

def digest(value):
    return hashlib.sha256(json.dumps(value).encode()).hexdigest()[:32]

def observation_gap(a):
    rc=a.get('rcs',{})
    return any(rc.get(k) for k in ('wifi','routes','meta','addr','nwam'))

def vacant_object(a):
    # A *single* existing, unaddressed DHCP object. No inference from
    # status exit 2, the absence of an address, or a remembered lease.
    return (a.get('config') in ('disabled','dhcp') and a.get('object_kind')=='dhcp'
            and a.get('object_name')==LINK+'/v4' and a.get('present') and a.get('abi')
            and not observation_gap(a)
            and a.get('object_state') in ('disabled','down','inaccessible','ok')
            and not (a.get('object_state')=='disabled' and 'U' in (a.get('object_current') or ''))
            and a.get('addr_form') in ('unspecified','zero','zero_prefix','empty')
            and a.get('rcs',{}).get('dhcp')==2 and a.get('lease')=='UNKNOWN'
            and a.get('client_attached') is False and a.get('duplicate_flag') is False
            and a.get('port_valid') is bool(a.get('net'))
            and not any(a.get(k) for k in ('managed','client_busy','client_unsafe','agent_id',
                'other_default','ip','address','gateway','gateways','route','tentative','ack_id',
                'checking_radio','leaving','fw_dead','fw_hold'))
            and not (a.get('survey') or {}).get('disabled'))

def seal_drop(s,parts,issue=False):
    # Root nonce in the volatile lock, replaced at DROP, radio and START.
    # A radio transfer covers only the next RUN of the exact destination.
    if parts[0]=='next':
        s=dict(s,started_ns=0,stops=parts[3])
    return client_stamp(s,['stopped',parts],issue)

def vacancy_conflict(a,flags,current):
    """Contradiction ends the transfer. Missing fields never prove vacancy."""
    rc=a.get('rcs',{})
    return (a.get('object_persistent') not in (None,flags)
            or a.get('object_current') not in (None,current)
            or a.get('object_name') not in (None,LINK+'/v4')
            or a.get('object_kind') not in (None,'dhcp') and not (
                rc.get('addr') and a.get('object_kind')=='missing' and a.get('config')=='unknown')
            or a.get('config') in ('static','conflict','missing')
            or a.get('object_state') in ('duplicate','tentative')
            or a.get('managed') and not rc.get('nwam') or rc.get('dhcp')==0
            or any(a.get(k) for k in ('client_attached','agent_id','client_busy','client_unsafe',
                'ip','address','gateway','gateways','route','other_default','ack_id',
                'duplicate_flag','tentative','fw_hold','fw_dead')))

def pending_port(a,tag):
    """Observation only. Never normalize a closed port into permission."""
    mode,when,dest,stops,origin,flags,prior,mac=tag
    if mode!='next' or not isinstance(prior,list) or len(prior)!=4:
        return False
    _,epoch,started,active=prior
    current=a.get('epoch')
    rc=a.get('rcs',{})
    if (type(epoch) is not int or type(stops) is not int or
            current not in (None,epoch,epoch+1) or a.get('stops') not in (None,stops,stops+1)
            or (a.get('survey') or {}).get('disabled') or vacancy_conflict(a,flags,active)):
        return False
    if current==epoch and a.get('started_ns') not in (None,started):
        return False
    if a.get('net'):
        if current==epoch:
            return digest(a['net'])==origin
        if digest(a['net'])!=dest:
            return False
        # A complete observation of the requested port must pass the
        # signature check. Do not mask an invalid signature as latency.
        return (not a.get('port_valid') or not a.get('present') or not a.get('abi')
                or a.get('client_attached') is None or a.get('checking_radio')
                or a.get('config')=='unknown' or observation_gap(a) or rc.get('dhcp')!=2)
    return True

def scoped(a,data):
    tag=data.get('stopped')
    if not tag:
        return a
    if isinstance(tag,list) and len(tag)==8:
        mode,when,dest,stops,origin,flags,prior,mac=tag
        if type(when) is int and 0<=time.monotonic_ns()-when<=30_000_000_000:
            if (vacant_object(a) and flags==a.get('object_persistent')
                    and isinstance(prior,list) and len(prior)==4 and prior[3]==a.get('object_current')
                    and (mode=='same' or mode=='next' and dest==digest(a.get('net'))
                         and a.get('started_ns') and type(stops) is int
                         and a.get('stops') in (stops,stops+1))
                    and mac and mac==seal_drop(a,tag[:-1])):
                return dict(a,config='dhcp',own_drop=True)
            if pending_port(a,tag):
                return dict(a,drop_wait=True)
    return dict(a,config='unknown') if a.get('config') in ('dhcp','missing') else a

def after_drop(s,data,run,cancelled):
    a=snapshot(run)
    # A down object may become disabled between samples. Track either
    # state when persistent flags are observable. Four-column historical
    # down samples retain the independently guarded empty-port path.
    if a.get('config')!='disabled' and not (s.get('object_persistent') or a.get('object_persistent')):
        return a,{}
    # The flag can trail DHCP status. Wait only for this known flag
    # transition. A different object, port or manager ends the attempt.
    end=time.monotonic()+1.5
    for _ in range(3):
        if (a.get('client_attached') is not True or cancelled() or time.monotonic()>=end
                or not vacant_object(dict(a,client_attached=False))
                or generation(a)!=generation(s) or s.get('net')!=a.get('net')
                or a.get('object_persistent')!=s.get('object_persistent')):
            break
        time.sleep(.10)
        if cancelled():
            return a,{}
        a=snapshot(run)
    # Only reached after a positive, independently checked DROP. The
    # permission is volatile. Losing the response must never replay it.
    if (cancelled() or not s.get('agent_id') or not vacant_object(a)
            or s.get('config')!='dhcp' or s.get('rcs',{}).get('dhcp')!=0
            or any(a.get(k)!=s.get(k) for k in ('net','epoch','started_ns','stops',
                       'fw_faults','fw_file','object_name','object_persistent'))
            or a.get('object_persistent') and ('U' in (a.get('object_current') or ''))
            or run is command and not (a.get('object_persistent') and a.get('object_current'))):
        return dict(a,config='unknown') if a.get('config') in ('dhcp','missing') else a,{}
    parts=['same',time.monotonic_ns(),data.get('destination'),s.get('stops'),
           digest(s['net']),a.get('object_persistent'),[digest(client_key(s)),*generation(s),a.get('object_current')]]
    tag=parts+[seal_drop(a,parts,True)]
    receipt=dict(stopped=tag)
    b=scoped(snapshot(run),receipt)
    if cancelled() or not b.get('own_drop'):
        return dict(a,config='unknown') if a.get('config') in ('dhcp','missing') else a,{}
    return b,receipt

# Bytes 0 and 1 are lock ranges, 2..33 hold the volatile helper nonce.
# The optional tail is one of two mutually exclusive records. A list is
# a paused empty object. A dict is a bounded first-radio observation.
# Neither carries a profile, password, network name or right to START.
def pause_record(value=None):
    global _local_pause
    if _control is None:
        if value is not None:
            _local_pause=value
        return _local_pause
    info=os.fstat(_control)
    if not stat.S_ISREG(info.st_mode) or info.st_uid or info.st_mode&0o077 or info.st_nlink!=1:
        return None
    if value is not None:
        raw=json.dumps(value,separators=(',',':')).encode('ascii') if value else b''
        if len(raw)>512:
            raise OSError('oversize observation')
        # Byte locks serialize the *same inode* across helper processes.
        # Never rename the lock. A short write is invalid, never a partial grant.
        os.ftruncate(_control,34)
        try:
            if raw and os.pwrite(_control,raw,34)!=len(raw):
                raise OSError('short observation')
            os.fsync(_control)
        except OSError:
            # Even a complete write may have failed to sync. Withdraw the
            # optional tail while holding both locks. Keep the active nonce.
            os.ftruncate(_control,34)
            raise
    raw=os.pread(_control,513,34)
    if not raw or len(raw)>512:
        return None
    try:
        return json.loads(raw)
    except (ValueError,UnicodeError,RecursionError):
        return None  # torn record, never infer authority

def pause_boot(run,expected):
    if not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{12}',expected) or expected=='0'*12:
        return False
    if run is command:
        from telemetry import boot_id
        return boot_id()[0]==expected
    return True

def park_drop(a,receipt,data,run):
    # Move the observation outside the operation only for a controlled
    # disconnect. Replace the old per-lease nonce, including for a long OFF.
    boot=data.get('stop_boot')
    if not (a.get('own_drop') and receipt and a.get('object_persistent')
            and type(a.get('stops')) is int and pause_boot(run,boot)):
        return
    record=[boot,*generation(a),a['stops'],a['object_persistent'],a.get('object_current'),
            digest([a.get('fw_faults'),a.get('fw_file')]),digest(a.get('net'))]
    mac=client_stamp(dict(a,net=None),['pause',record],True)
    if mac:
        pause_record(record+[mac])

def paused(a,run):
    """Recognize a known empty LIF, including the exact port after a refused disconnect."""
    try:
        record=pause_record()
    except OSError:
        return a  # unavailable proof never authorizes reuse of an empty object
    if not isinstance(record,list) or len(record)!=9:
        return a
    boot,epoch,start,stops,flags,active,fw,origin,mac=record
    if not pause_boot(run,boot):
        return a
    # A missing read cannot authorize a command. An observed contradiction
    # permanently retires the record, even if a later read looks normal.
    foreign=(vacancy_conflict(a,flags,active)
             or a.get('epoch') not in (None,epoch) or a.get('started_ns') not in (None,start)
             or type(stops) is not int or a.get('stops') not in (None,stops,stops+1))
    if foreign:
        pause_record([])
        return a
    if (not a.get('present') or not a.get('abi') or a.get('leaving') or a.get('checking_radio')
            or observation_gap(a)):
        return a
    if (digest([a.get('fw_faults'),a.get('fw_file')])!=fw
            or a.get('object_persistent')!=flags or a.get('object_current')!=active
            or 'U' in (a.get('object_current') or '')):
        pause_record([])
        return a
    if a.get('net') and (a.get('stops')!=stops or digest(a['net'])!=origin):
        pause_record([])
        return a
    if (a.get('survey') or {}).get('disabled'):
        return a
    if (not vacant_object(a) or not mac or mac!=client_stamp(dict(a,stops=stops,net=None),['pause',record[:-1]])):
        return a
    return dict(a,config='dhcp',resume_boot=boot,resume_key=digest([mac,probe_key(a)]))

def retire_detached(s,data,old,run,cancelled):
    # The helper recomputes the original START stamp using the last RUN
    # counters still exported by RC4 until the next iwx_run().
    gen=data.get('generation')
    def matches(a):
        if (old[2]!='wpa' and not protected_exit(data) or not detached(a,gen) or client_key(a)!=data.get('client_proof')
                or cancelled()):
            return False
        agent=a.get('agent_id','' if run is command else 'local')
        scope=data.get('departure')
        if scope is not None:
            if (not isinstance(scope,list) or len(scope)!=5 or type(scope[0]) is not int
                    or not 0<=time.monotonic_ns()-scope[0]<=30_000_000_000
                    or a.get('epoch')!=1 or old[2]!='wpa' or not unaddressed(a)
                    or a.get('primary') is not scope[1] or type(scope[1]) is not bool
                    or any(type(n) is not int or type(a.get(k)) is not int or not 0<=n<=a[k]<2**32
                           for n,k in zip(scope[2:],('dhcp_sent','dhcp_recv','dhcp_bad')))):
                return False
            stamp=departure_stamp(dict(a,net=old),agent,scope)
        else:
            stamp=client_stamp(dict(a,net=old),agent)
        return bool(stamp and stamp==data.get('client_stamp'))
    if not matches(s) or not matches(snapshot(run)) or cancelled():
        return dict(rc=17,stage='guard')
    if 'departure' in data:
        # Invalidate the provisional tag before the only permitted DROP.
        if not client_stamp(s,['spent-departure'],issue=True) or cancelled():
            return dict(rc=17,stage='guard')
    rc=stop_client(s,run)
    if rc:
        return dict(rc=rc,stage='drop')
    a,receipt=after_drop(s,data,run,cancelled)
    if protected_exit(data) and radio_only(a,gen) and not cancelled():
        # Different domain from the START receipt. Not persisted, and
        # unusable after the next RUN or a change of destination.
        return dict(rc=16,stage='drain',radio_token=radio_token(a,data['exit_to']))
    return dict(rc=0 if detached(a,gen,True) else 16,stage='drain',**receipt)

def transfer_token(s,dest,automatic):
    return client_stamp(s,['transfer',dest,automatic,client_key(s)])

def retire_client(s,data,net,run,cancelled):
    # A new explicit intent may supersede our own *accepted* START.
    # This is deliberately separate from drain_source() and its BOUND guard.
    dest=data.get('transfer')
    auto=data.get('automatic')
    if dest is not None and (type(auto) is not bool or not isinstance(dest,list)
            or len(dest)!=3 or target(*dest)!=dest or net[2]!='wpa'
            or auto!=(dest!=net) or data.get('exit_to') is not None):
        return dict(rc=17,stage='guard')
    def matches(a):
        if data.get('route_repair') and not missing_route(a):
            return False
        if dest is not None and not usable(a):
            return False
        permitted=(boot_waiting(a) if data.get('boot_repair') else
                   controllable(a,allow_open=protected_exit(data)))
        if (not permitted or a['net']!=net or generation(a)!=data.get('generation')
                or client_key(a)!=data.get('client_proof') or cancelled()):
            return False
        agent=a.get('agent_id','' if run is command else 'local')
        expected=client_stamp(a,agent)
        return bool(expected and expected==data.get('client_stamp'))
    if not matches(s) or not matches(snapshot(run)) or cancelled():
        return dict(rc=17,stage='guard')
    rc=stop_client(s,run)
    if rc:
        return dict(rc=rc,stage='drop')
    a,receipt=after_drop(s,data,run,cancelled)
    if not drained(a,net,generation(s)):
        # DAD teardown may lag an otherwise complete DROP. This is only
        # a request to observe. It cannot authorize either WPA or START.
        settling=a.get('tentative') and drained(dict(a,tentative=False),net,generation(s))
        return dict(rc=16,stage='drain',settling=bool(settling))
    b=scoped(snapshot(run),receipt)
    if (not drained(b,net,generation(s)) or a['config']!=b['config']
            or probe_key(a)!=probe_key(b) or any(b.get(k)!=s.get(k) for k in ('stops','fw_faults','fw_file'))):
        return dict(rc=16,stage='drain')
    result=dict(rc=0,stage='drain',proof=probe_key(b),**receipt)
    if dest is not None:
        result.update(transfer_token=transfer_token(b,dest,auto))
    return result

def drain_source(s,data,net,run,cancelled):
    # Quiesce only a verified old lease on an explicitly selected handover.
    # No release on the new ESS, no deletion of ipadm objects or global routes.
    if (not usable(s) or s.get('port_valid') is not True or s.get('net')!=net
            or not s.get('ack_id') or not s.get('started_ns') or s.get('tentative')
            or s.get('leaving') or generation(s)!=data.get('generation')
            or probe_key(s)!=data.get('proof')):
        return dict(rc=16,stage='guard')
    rc=stop_client(s,run)
    if rc:
        return dict(rc=rc,stage='drop')
    a,receipt=after_drop(s,data,run,cancelled)
    if not drained(a,net,generation(s)):
        return dict(rc=16,stage='drain')
    return dict(rc=0,stage='drain',proof=probe_key(a),**receipt)

def waiting_for_dad(s):
    """Observation only. Never use this predicate to stop a client."""
    return bool(s.get('lease')=='PRE_BOUND' and s.get('tentative')
                and s.get('carrier') is True and s.get('interface_up') is True
                and s.get('port_valid') is True and s.get('client_attached') is True
                and s.get('dhcp_sent',0)>0 and s.get('dhcp_bad')==0
                and type(s.get('dhcp_recv')) is int and 0<=s['dhcp_recv']<2**32
                and not any(s.get(k) for k in ('client_busy','checking_radio','route',
                    'gateways','published','other_default','duplicate_flag','ack_id'))
                and not read_gap(s))

def boot_route_transition(first,second):
    """Compare two valid, reply-free BOUND reads. Authorizes a reread only."""
    empty,routed=(first,second) if second.get('route') else (second,first)
    if (empty.get('lease')!='BOUND' or not empty.get('ack_router') or not empty.get('ack_id')
            or empty.get('route') or empty.get('gateway') or empty.get('gateways')
            or not routed.get('route') or not routed.get('onlink') or not routed.get('ack_match')
            or routed.get('gateways')!=[routed.get('gateway')]):
        return False
    # Project only route-derived fields for comparison. No constructed
    # snapshot ever goes to a helper or to the authorization path.
    fields=('gateway','gateways','route','route_id','ack_match')
    return client_key(dict(empty,**{k:routed.get(k) for k in fields}))==client_key(routed)

def boot_waiting(s):
    """No reply, even for a cached BOUND from stop_init_reboot()."""
    if (s.get('carrier') is False or s.get('interface_up') is False or s.get('duplicate_flag')
            or s.get('dhcp_recv')!=0 or s.get('dhcp_bad')!=0 or s.get('other_default')
            or s.get('tentative') or s.get('published') or s.get('dhcp_sent',0)<=0):
        return False
    if s.get('lease')=='BOUND' and (not s.get('ack_address_match') or s.get('ack_rc')):
        return False
    return (s.get('lease') in ('INIT_REBOOT','SELECTING','BOUND')
            and controllable(s,allow_open=True,boot_silent=True))

def boot_observable(s):
    # A rejected offer is evidence of neither a live lease nor silence.
    # Keep observing the very same client. Do not repair it on that basis.
    if s.get('client_busy') or s.get('tentative') or s.get('checking_radio'):
        return False
    if boot_waiting(s) or controllable(s,allow_open=True):
        return True
    return (s.get('lease')=='INIT_REBOOT' and not s.get('ip') and not s.get('address')
            and not s.get('route') and not s.get('gateways') and not s.get('ack_id')
            and s.get('dhcp_sent',0)>0 and s.get('dhcp_recv')==s.get('dhcp_bad'))

def hold_observation(value):
    # Helper-side only. Losing this optional record cannot undo a prior
    # radio operation. Never turn a write failure into a radio retry.
    try:
        pause_record(value)
    except OSError:
        pass

def bind_boot(s,data,net,run,cancelled):
    # Resume ONLY a helper-witnessed association. The caller side file
    # holds no lease authority. Never extend the original observation.
    tag=data.get('observation')
    try:
        slot=pause_record()
    except OSError:
        slot=None
    if (not isinstance(slot,dict) or set(slot)!={'id','key','at','stops','sent','counts','port','done'}
            or not isinstance(slot.get('key'),str) or not re.fullmatch('[a-f0-9]{64}',slot['key'])
            or type(slot.get('at')) is not int or type(slot.get('sent')) is not int
            or type(slot.get('stops')) is not int):
        slot=None
    if tag is not None:
        if (not slot or not isinstance(tag,str) or not re.fullmatch('[a-f0-9]{32}',tag)
                or slot.get('id')!=tag or data.get('boot_ticket')!='resume'
                or net[2]!='wpa' or slot.get('port') not in (None,generation(s))
                or data.get('generation')!=generation(s) or read_gap(s)):
            return dict(rc=16,stage='guard')
        seen=slot.get('counts')
        now=data.get('boot_counts')
        if (not isinstance(now,list) or len(now)!=3 or not isinstance(seen,list) or len(seen)!=3
                or any(type(a) is not int or type(b) is not int or a<b for a,b in zip(now,seen))):
            hold_observation([])
            return dict(rc=16,stage='guard')
        data=dict(data,boot_ticket=slot['key'],boot_time=slot['at'],
                  boot_stops=slot['stops'],boot_sent=slot['sent'])
    elif slot and (slot.get('key')!=data.get('boot_ticket') or slot.get('done')):
        slot=None
    result=observe_boot(s,data,net,run,cancelled,slot)
    if slot:
        if result.get('rc')==17:
            hold_observation(dict(slot,port=data['generation'],counts=result['counts']))
        elif not result['rc']:
            # A returning worker can also die before committing the receipt.
            # Keep the SAME seal, nonce and absolute deadline on every read.
            # No renewed permission and no second client command.
            seal=[digest([result['client_stamp'],s.get('primary')]),client_key(s),
                  unaddressed(s) and s['dhcp_recv']==s['dhcp_bad']]
            hold_observation(dict(slot,port=generation(s),done=seal,
                counts=[s['dhcp_sent'],s['dhcp_recv'],s['dhcp_bad']]))
        else:
            hold_observation([])
    return result

def observe_boot(s,data,net,run,cancelled,slot):
    # Exchange the short-lived pre-carrier witness for a current RUN
    # stamp. Observation only. No dhcpagent command or cache operation.
    when=data.get('boot_time')
    sent=data.get('boot_sent')
    stops=data.get('boot_stops')
    floor=data.get('boot_counts')
    def continuous(a):
        if (type(when) is not int or not 0<=time.monotonic_ns()-when<=30_000_000_000
                or a.get('epoch')!=1 or a.get('net')!=net or generation(a)!=data.get('generation')
                or type(stops) is not int or a.get('stops') not in (stops,stops+1)
                or type(sent) is not int or sent<0
                or not a.get('agent_id') or a.get('client_attached') is not True
                or any(type(a.get(k)) is not int or not 0<=a[k]<2**32
                       for k in ('dhcp_sent','dhcp_recv','dhcp_bad'))
                or a.get('duplicate_flag') or a.get('other_default') or a.get('published')
                or a.get('config')!='dhcp' or not a.get('present') or not a.get('abi')
                or a.get('client_unsafe') or a.get('managed') or a.get('leaving')
                or a.get('rcs',{}).get('dhcp')!=0 or a.get('port_valid') is not True
                or a.get('fw_dead') or a.get('fw_hold') or cancelled()):
            return False
        if (not isinstance(floor,list) or len(floor)!=3 or
                any(type(x) is not int or not 0<=x<=a[k] for x,k in
                    zip(floor,('dhcp_sent','dhcp_recv','dhcp_bad'))) or floor[0]<sent):
            return False
        if slot and slot.get('done'):
            stamp=client_stamp(a,a['agent_id'])
            done=slot['done']
            if (not stamp or not isinstance(done,list) or len(done)!=3
                    or done[0]!=digest([stamp,a.get('primary')])):
                return False
            # An unaddressed client (possibly after a NAK) can progress while
            # the manager is closed. Reject a cached address on this edge.
            return done[1]==client_key(a) or (done[2] is True and (
                    unaddressed(a) and a['dhcp_recv']==a['dhcp_bad'] or a['lease']=='BOUND'
                    and a.get('ack_id') and a.get('ack_match') and a.get('onlink')
                    and response_evidence(a)))
        key=boot_ticket(dict(a,stops=stops),net,sent,when)
        return bool(key and key==data['boot_ticket'])
    # A busy client, DAD or a new answer can be observed again. A
    # contradiction invalidates this ticket even if the next read recovers.
    wait=False
    for a in (s,None):
        if a is None:
            a=snapshot(run)
        if read_gap(a):
            # One missing field must not hide an observed contradiction.
            if (cancelled() or type(when) is not int or
                    not 0<=time.monotonic_ns()-when<=30_000_000_000 or
                    any(a.get(k) is not None and a[k]!=v
                        for k,v in zip(('epoch','started_ns'),data.get('generation',[]))) or
                    a.get('net') and a['net']!=net or a.get('client_attached') is False):
                return dict(rc=16,stage='guard')
            if a.get('rcs',{}).get('dhcp')==0:
                current=[a.get(k) for k in ('dhcp_sent','dhcp_recv','dhcp_bad')]
                if (not isinstance(floor,list) or len(floor)!=3 or
                        any(type(x) is not int or type(y) is not int or not 0<=x<=y<2**32
                            for x,y in zip(floor,current)) or
                        a.get('agent_id') and boot_ticket(dict(a,stops=stops),net,sent,when)!=data.get('boot_ticket')):
                    return dict(rc=16,stage='guard')
                floor=current
            return dict(rc=17,stage='guard',counts=floor)
        if not continuous(a):
            return dict(rc=16,stage='guard')
        floor=[a['dhcp_sent'],a['dhcp_recv'],a['dhcp_bad']]
        if client_key(a)!=data.get('binding'):
            return dict(rc=17,stage='guard',counts=floor)
        wait|=(a.get('carrier') is False or a.get('interface_up') is False or not boot_observable(a))
    if cancelled() or not 0<=time.monotonic_ns()-when<=30_000_000_000:
        return dict(rc=16,stage='guard')
    if wait:
        result=dict(rc=17,stage='guard',counts=floor)
        # Reaching here requires two complete helper observations with
        # identical client keys on the original authenticated first port.
        if net[2]=='wpa' and waiting_for_dad(s) and waiting_for_dad(a):
            result['dad_pending']=True
        if (net[2]=='wpa' and unaddressed(s) and unaddressed(a)
                and not (s.get('checking_radio') or a.get('checking_radio'))
                and all(x.get('client_busy') or x.get('tentative') or x.get('carrier') is False
                        for x in (s,a))):
            scope=[when,s['primary'],*floor]
            result.update(departure=scope,agent_id=s['agent_id'],
                          client_stamp=departure_stamp(s,s['agent_id'],scope))
        return result
    stamp=client_stamp(s,s['agent_id'],issue=not (slot and slot.get('done')))
    if not stamp:
        return dict(rc=16,stage='guard')
    return dict(rc=0,stage='boot_bind',agent_id=s['agent_id'],client_stamp=stamp,boot_bound=True)

def fresh(s,data,net,run,cancelled=lambda:False):
    if 'boot_ticket' in data:
        return bind_boot(s,data,net,run,cancelled)
    def matches(a):
        if 'empty_proof' in data and (not drained(a,net,data.get('generation'))
                or a.get('config')!=s.get('config') or a.get('config')!=data.get('empty_config',s.get('config'))
                or data['empty_proof']!=probe_key(a) or cancelled()):
            return False
        return (a.get('present') and a.get('abi') and not a.get('managed')
                and not a.get('fw_dead') and not a.get('fw_hold')
                and a.get('port_valid',True) is True and not a.get('checking_radio')
                and a.get('net')==net and a.get('started_ns') and not a.get('leaving')
                and data.get('generation')==generation(a)
                and not (a.get('survey') or {}).get('disabled')
                and a.get('config') in ('missing','dhcp'))
    if not matches(s) or cancelled():
        return dict(rc=17,stage='guard')
    start=time.monotonic()
    def result(rc,stage):
        return dict(rc=rc,stage=stage,ipc_ms=int((time.monotonic()-start)*1000))
    rc=0 if 'empty_proof' in data else stop_client(s,run)
    if rc:
        return result(rc,'drop')
    a=scoped(snapshot(run),data)
    if (not matches(a) or a['ip'] or a['tentative'] or a['route'] or
            a.get('rcs',{}).get('dhcp')!=2):
        return result(16,'drain')
    if cancelled():
        return result(16,'guard')
    try:
        discard_cache()
    except OSError:
        return result(16,'cache')
    # Preserve the ipadm address object. With no object use the original
    # ipadm create operation, never create a second logical interface.
    # A cleared zero-address LIF may temporarily be hidden by libipadm.
    # Never reapply DHCP_PRIMARY. make_primary can demote other v4/v6 PIFs.
    cmd=([IP,'create-addr','-T','dhcp','-w','0','iwx0/v4']
         if a['config']==s['config']=='missing' else IFC+['start','wait','0'])
    # Observe before the final existing guard, never instead of that guard.
    before_id=agent_id() if run is command and 'empty_proof' in data else ''
    if 'empty_proof' in data and (not matches(scoped(snapshot(run),data)) or cancelled()):
        return result(16,'guard')
    if data.get('stopped') and (not a.get('own_drop') or
            not client_stamp(a,['spent-stop'],issue=True) or cancelled()):
        return result(16,'guard')
    reply=result(run(cmd,6)[0],'start')
    if not reply['rc'] and 'empty_proof' in data:
        agent=agent_id() if run is command else s.get('agent_id','local')
        # A failed identity observation is not permission to START again.
        # Only retry the read within this same successful invocation. Never
        # reconstruct a receipt in a later poll or from BOUND alone.
        # If START spawned the first agent, independently recheck that
        # new identity and the interface before sealing it. With neither
        # identity available, a later poll cannot recreate the evidence.
        if run is command and bool(before_id)!=bool(agent) and not cancelled():
            expected=before_id or agent
            agent=''
            after=snapshot(run)
            if (not cancelled() and not read_gap(after) and controllable(after)
                    and after.get('agent_id')==expected and after.get('client_attached') is True
                    and after.get('duplicate_flag') is False and not after.get('other_default')
                    and not after.get('published') and after.get('object_name')==LINK+'/v4'
                    and all(a.get(k)==after.get(k) for k in
                            ('net','epoch','started_ns','stops','fw_faults','fw_file'))
                    and agent_id()==expected and not cancelled()):
                agent=expected
        if before_id and agent!=before_id or cancelled():
            agent=''
        try:
            reply.update(client_stamp=client_stamp(a,agent,True),agent_id=agent)
        except OSError:
            # START may have succeeded. Do not retry or grant a future DROP.
            reply.update(client_stamp='',agent_id='')
    return reply

def probe_key(s):
    # Recompute from the privileged snapshot. No target, path or address
    # supplied by the requester is used to construct the ioctl.
    from reach import identity
    return hashlib.sha256(json.dumps(identity(s)).encode('utf-8')).hexdigest()

def xarp_request(gateway):
    # c893fd03ad amd64 net/if_arp.h + net/if_dl.h + sys/socket_impl.h.
    # sockaddr_storage(256), sockaddr_dl(252), int. Select by sdl_nlen;
    # illumos SIOCDXARP with an empty name may select a different interface.
    import struct
    buf=bytearray(512)
    struct.pack_into('=H2x4s',buf,0,2,ipaddress.IPv4Address(gateway).packed)
    struct.pack_into('=HHBBBB4s',buf,256,25,0,0,4,0,0,b'iwx0')
    return buf

def invalidate_incomplete(gateway,still_current):
    import socket,struct
    if (sys.platform!='sunos5' or os.uname().version!='illumos-c893fd03ad'
            or sys.byteorder!='little' or struct.calcsize('P')!=8):
        return 95
    # SIOCGXARP and SIOCDXARP use sizeof(xarpreq) & IOCPARM_MASK.
    # Query the specifically named interface. Fail closed on authority,
    # publication, permanent mappings and any existing hardware address.
    def pending(fd):
        buf=xarp_request(gateway)
        fcntl.ioctl(fd,0xc00069a7,buf,True)
        family,index,_,n,alen,_,name=struct.unpack_from('=HHBBBB4s',buf,256)
        flags=struct.unpack_from('=I',buf,508)[0]
        if (family!=25 or not index or index!=socket.if_nametoindex(LINK) or
                name!=b'iwx0' or n!=4 or alen!=6 or flags not in (1,3)
                or any(buf[268:274])):
            return False
        return True
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as fd:
        if not pending(fd) or not still_current() or not pending(fd):
            return 16
        fcntl.ioctl(fd,0x800069a8,xarp_request(gateway),True)
    return 0

def repair_gateway(s,data,run,cancelled):
    from reach import neighbour,route
    def allowed(a):
        return (usable(a) and not a.get('managed') and not a.get('tentative')
                and a.get('net')==data.get('net') and a['net'][2]=='wpa'
                and a.get('lease')=='BOUND' and a.get('port_valid') is True
                and a.get('started_ns') and generation(a)==data.get('generation')
                and a.get('ack_id') and probe_key(a)==data.get('proof')
                and a.get('gateways')==[a['gateway']] and a['address']!=a['gateway']
                and a.get('survey') and not a['survey'].get('disabled')
                and a['survey'].get('phase') not in (1,4) and not a.get('published')
                and not a.get('leaving') and not cancelled())
    if not allowed(s):
        return dict(rc=16,stage='guard')
    gateway=s['gateway']
    def revalidate():
        return (allowed(snapshot(run)) and route(gateway)=='iwx'
                and neighbour(gateway,run)=='incomplete' and not cancelled())
    if not revalidate():
        return dict(rc=16,stage='guard')
    try:
        rc=invalidate_incomplete(gateway,revalidate)
        return dict(rc=rc,stage='arp')
    except OSError as exc:
        return dict(rc=125,stage='arp',errno=exc.errno)

def perform(action,data,run=command,prop=setprop,cancelled=lambda:False):
    if action=='status':
        a=snapshot(run)
        return dict(rc=0,state=scoped(a,data) if data.get('stopped') else paused(a,run))
    if action=='scan':
        # The native scan may set IFF_UP. Do not start it under NWAM.
        s=paused(snapshot(run),run)
        # An attached survey is never permission to start foreground
        # discovery after a disconnect or a different RUN.
        if 'survey_run' in data:
            pair=data['survey_run']
            if (not s.get('net') or s.get('leaving') or not s.get('survey')
                    or s.get('fw_dead') or s.get('checking_radio')==1 or s.get('port_valid') is False
                    or not isinstance(pair,list) or len(pair)!=2
                    or any(type(x) is not int or x<0 for x in pair)
                    or not pair[1] or pair!=generation(s)):
                return dict(stage='guard',rc=16,aps=[])
        if (s.get('fw_hold') or not s['present'] or s.get('abi') is False or s['managed'] or cancelled()
                or (s.get('survey') or {}).get('disabled')):
            return dict(stage="guard",rc=16,aps=[])
        if not s.get('net') and s.get('config','missing') not in ('missing','dhcp'):
            return dict(stage='guard',rc=16,aps=[])
        if s.get('net'):
            from survey import scan
            return scan(prop,cancelled=cancelled)
        detail={}
        if run is command and sys.platform=='sunos5' and s.get('survey'):
            from survey import foreground
            result=foreground(cancelled)
            if result is not None:
                return result
        args=[DL,'scan-wifi','-p','-o','LINK,ESSID,BSSID,SEC,STRENGTH,SPEED,MODE',LINK]
        rc,out=run(args,18,detail=detail) if run is command else run(args,18)
        return dict(rc=rc,stage='dladm',source='foreground',aps=networks(out) if not rc else [],**detail)
    if action not in ('wpa','open','radio_off','radio_on','leave','dhcp','renew','fresh','drain','repair'):
        return dict(rc=2)
    net=target(*data['net']) if action not in ('leave','radio_on','radio_off') else None
    s=scoped(snapshot(run),data)
    resume=data.get('resume_key')
    if resume:
        if (action not in ('wpa','open') or data.get('stopped') or cancelled()):
            return dict(rc=17,stage='guard')
        s=paused(s,run)
        if s.get('resume_key')!=resume or s.get('resume_boot')!=data.get('resume_boot'):
            return dict(rc=17,stage='guard')
    if data.get('stopped') and (not s.get('own_drop') or action not in ('fresh','wpa','open')
            or action=='fresh' and 'empty_proof' not in data
            or action!='fresh' and (data['stopped'][0]!='same' or data['stopped'][2]!=digest(net))):
        return dict(rc=17,stage='guard')
    if action in ('radio_off','radio_on'):
        if (not radio_allowed(s) or cancelled() or action=='radio_on' and
                (s.get('survey') or {}).get('disabled') and s.get('net')):
            return dict(stage='guard',rc=16)
    elif action=='fresh' and 'boot_ticket' in data and read_gap(s):
        return bind_boot(s,data,net,run,cancelled)
    elif not s['present'] or s.get('abi') is False or s['managed'] or s['config'] not in ('missing','dhcp'):
        return dict(stage="guard",rc=16)
    drop=None
    skipped=False
    if action in ('radio_off','leave') and 'epoch' in s and s.get('config')=='dhcp':
        # Power intent never authorizes a DHCP operation. Only a
        # separately confirmed current RUN can request cleanup.
        def owned(a):
            if (not data.get('lease_proof') or a.get('managed') or not usable(a)
                    or a.get('client_busy') or a.get('client_unsafe') or a.get('leaving')
                    or a.get('client_attached',True) is not True or a.get('tentative')
                    or client_key(a)!=data['lease_proof']):
                return False
            if data.get('lease_stamp') is not None:
                stamp=client_stamp(a,a.get('agent_id',''))
                return bool(stamp and stamp==data.get('lease_stamp'))
            return True
        skipped=not (owned(s) and owned(snapshot(run)) and not cancelled())
        drop=2 if skipped else stop_client(s,run)
        if not drop and data.get('lease_stamp'):
            a,receipt=after_drop(s,data,run,cancelled)
            if receipt and not cancelled():
                park_drop(a,receipt,data,run)
    if action in ('radio_on','radio_off'):
        if 'epoch' in s:
            last=snapshot(run)
            if not radio_allowed(last) or generation(last)!=generation(s) or cancelled():
                return dict(stage='guard',rc=16,drop_rc=drop,drop_skipped=skipped)
        return dict(drop_rc=drop,drop_skipped=skipped,rc=prop(b'_ax217_action',b'v1-off' if action=='radio_off' else b'v1-on'))
    if (s.get('survey') or {}).get('disabled'):
        return dict(stage='guard',rc=16)
    if action=='leave':
        if 'epoch' in s:
            last=snapshot(run)
            if (not radio_allowed(last) or generation(last)!=generation(s)
                    or last.get('net')!=s.get('net') or cancelled()):
                return dict(stage='guard',rc=16,drop_rc=drop,drop_skipped=skipped)
        return dict(drop_rc=drop,drop_skipped=skipped,rc=prop(b'_ax216_control',b'leave'))
    if s.get('fw_dead') or s.get('fw_hold'):
        return dict(stage='guard',rc=16)
    if action=='repair':
        return repair_gateway(s,data,run,cancelled)
    if action in ('drain','renew') and 'lease_proof' in data:
        def stable(a):
            if (not usable(a) or a.get('managed') or a.get('tentative') or a.get('leaving')
                    or a.get('client_attached',True) is not True or a.get('client_busy')
                    or a.get('client_unsafe') or a.get('rcs',{}).get('dhcp')!=0
                    or a.get('net')!=net or generation(a)!=data.get('generation')
                    or client_key(a)!=data['lease_proof']):
                return False
            if data.get('lease_stamp') is None:
                return run is not command  # legacy direct adapter, never live IPC
            agent=a.get('agent_id','' if run is command else 'local')
            stamp=client_stamp(a,agent)
            return bool(stamp and stamp==data['lease_stamp'])
        if not stable(s) or cancelled() or not stable(snapshot(run)) or cancelled():
            return dict(rc=17,stage='guard')
    if action=='drain':
        if 'client_proof' in data and data.get('detached') is True:
            return retire_detached(s,data,net,run,cancelled)
        if 'client_proof' in data:
            return retire_client(s,data,net,run,cancelled)
        return drain_source(s,data,net,run,cancelled)
    if action=='fresh':
        return fresh(s,data,net,run,cancelled)
    if action in ('dhcp','renew'):
        if 'epoch' in s and (s['lease'] in PENDING or s['tentative']
                             or data.get('generation')!=generation(s)):
            return dict(stage='guard',rc=16)
        if s['net']!=net:
            return dict(stage="guard",rc=17)
        if action=='dhcp' and (usable(s) or s['tentative'] or s['lease'] in PENDING):
            return dict(rc=0)
        if s['config']=='missing':
            cmd=[IP,'create-addr','-T','dhcp','-w','0','iwx0/v4']
        else:
            cmd=[IP,'refresh-addr','iwx0/v4']
        if 'client_proof' in data:
            def owns(a):
                if (action!='renew' or not missing_route(a) or a['net']!=net
                        or generation(a)!=data.get('generation') or client_key(a)!=data['client_proof']):
                    return False
                agent=a.get('agent_id','' if run is command else 'local')
                stamp=client_stamp(a,agent)
                return bool(stamp and stamp==data.get('client_stamp'))
            if not owns(s) or cancelled() or not owns(snapshot(run)) or cancelled():
                return dict(rc=17,stage='guard')
        start=time.monotonic()
        detail={}
        rc=(run(cmd,9,detail=detail) if run is command else run(cmd,9))[0]
        detail.setdefault('reason',{124:'timeout',126:'permission',127:'missing',0:'ok'}.get(rc,'exit'))
        return dict(rc=rc,stage='ipadm',ipc_ms=int((time.monotonic()-start)*1000),**detail)
    if 'held_source' in data and (action!='wpa' or data.get('auto') is not False
            or not usable(s) or s.get('tentative') or s.get('leaving')
            or data.get('old_run')!=generation(s) or probe_key(s)!=data['held_source']):
        return dict(stage='guard',rc=16)
    if 'detached_run' in data:
        def ready_for_radio(a):
            if data.get('detached_key')!=client_key(a):
                return False
            if 'radio_token' not in data:
                return detached(a,data['detached_run'],True)
            return (action=='wpa' and data.get('auto') is False and net[2]=='wpa'
                    and radio_only(a,data['detached_run']) and data['radio_token']
                    and radio_token(a,net)==data['radio_token'])
        if not ready_for_radio(s) or not ready_for_radio(scoped(snapshot(run),data)):
            return dict(stage='guard',rc=16)
    source=data.get('drained_from')
    if source is not None and (data.get('auto') or source==net or not drained(s,source,data.get('old_run'))
            or probe_key(s)!=data.get('old_proof')):
        return dict(stage='guard',rc=16)
    granted=(action=='open' and net[2]=='none' and 'epoch' in s and data.get('auto') is True
             and data.get('open_grant')==net and data.get('pmk') is None)
    if action=='open' and not granted and (data.get('auto') or data.get('pmk') or
            ('epoch' in s and data.get('auto') is not False)):
        return dict(stage='guard',rc=18)
    transferred='transfer_token' in data
    if transferred:
        auto=data.get('auto')
        old=data.get('switch_from') if auto else net
        def closed(a):
            return (drained(a,old,data.get('old_run')) and data['transfer_token']
                    and data['transfer_token']==transfer_token(a,net,auto))
        if (type(auto) is not bool or not old or action!='wpa' and not granted
                or not closed(s) or not closed(scoped(snapshot(run),data))):
            return dict(stage='guard',rc=17)
    if data.get('switch_from'):
        if (not data.get('auto') or (action!='wpa' and not granted) or data['switch_from']!=s['net']
                or not (transferred or usable(s)) or s.get('tentative') or net==s['net']):
            return dict(stage="guard",rc=18)
    elif data.get('auto') and s['net'] and not (
            resume and action=='wpa' and net==s['net']):
        return dict(stage="guard",rc=18)
    boot=first_port(s) or 'boot_key' in data
    wait=False
    if boot:
        def compatible(a):
            return (admission(a) in ('vacant','boot_wait') and not (a.get('survey') or {}).get('disabled')
                    and boot_key(a)==data.get('boot_key')
                    and a.get('dhcp_sent',-1)>=data.get('boot_sent',-1) and not cancelled())
        if not compatible(s) or not compatible(snapshot(run)) or cancelled():
            return dict(stage='guard',rc=17)
        wait=admission(s)=='boot_wait'
    def radio(key,value):
        if cancelled():
            return dict(stage='guard',rc=17)
        tag=data.get('stopped')
        if tag and (not scoped(snapshot(run),data).get('own_drop') or cancelled()):
            return dict(rc=17,stage='guard')
        if resume:
            # A new selection can only request association, not START.
            # Bind a fresh ticket to this target after the ioctl succeeds.
            b=paused(snapshot(run),run)
            if b.get('resume_key')!=resume or cancelled():
                return dict(rc=17,stage='guard')
            tag=['same',time.monotonic_ns(),digest(net),b['stops'],digest(b.get('net')),
                 b['object_persistent'],[resume,*generation(b),b.get('object_current')],None]
        rc=prop(key,value)
        if tag and not rc:
            parts=['next']+tag[1:-1]
            new=dict(s,net=net,epoch=s['epoch']+1)
            return dict(rc=0,stopped=parts+[seal_drop(new,parts,True)])
        if wait and not rc:
            when=time.monotonic_ns()
            proof=boot_ticket(s,net,data['boot_sent'],when,issue=True)
            tag=data.get('observation')
            if (proof and action=='wpa' and data.get('auto') is True
                    and isinstance(tag,str) and re.fullmatch('[a-f0-9]{32}',tag)):
                hold_observation(dict(id=tag,key=proof,at=when,stops=s['stops'],
                    sent=data['boot_sent'],counts=[s['dhcp_sent'],s['dhcp_recv'],s['dhcp_bad']],
                    port=None,done=None))
            return dict(rc=0,boot_ticket=proof,boot_time=when,boot_stops=s.get('stops'))
        return dict(rc=rc)
    ssid,ap,mode=net
    val=(ap+':'+ssid).encode('utf-8')
    if action=='open' and mode=='none':
        return radio(b'_ax216_control',val)
    pmk=data.get('pmk','')
    if action!='wpa' or mode!='wpa' or not re.fullmatch('[a-f0-9]{64}',pmk):
        return dict(rc=2)
    return radio(b'_wpa_psk',pmk.encode()+b':'+val)

def reserve(fd):
    # Byte 0 serializes supervisors. Byte 1 survives a supervisor timeout
    # while the old worker is inside an uninterruptible system call.
    fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB,2)
    fcntl.lockf(fd,fcntl.LOCK_UN,1,1)

def worker_lock(fd):
    fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB,1,1)

def reap(pid):
    for _ in range(50):
        if os.waitpid(pid,os.WNOHANG)[0]:
            return True
        time.sleep(0.02)
    return False

def watched(action,request,cancelled):
    # The existing watch pipe carries EOF only. Abort subsequent OS
    # queries after OFF/close; never interrupt a state-changing command.
    if action!='status' and not (action=='fresh' and 'boot_ticket' in request):
        return perform(action,request,cancelled=cancelled)
    from axio import observation_cancel
    token=observation_cancel.set(cancelled)
    try:
        return perform(action,request,cancelled=cancelled)
    except InterruptedError:
        return dict(rc=16,stage='guard')
    finally:
        observation_cancel.reset(token)

def main():
    global _control
    if os.getuid()!=0 or os.geteuid()!=0 or len(sys.argv)!=2:
        return 126
    os.chdir('/')
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    action=sys.argv[1]
    if action not in ('status','scan','radio_on','radio_off','wpa','open','dhcp','renew','fresh','drain','repair','leave'):
        return 2
    import signal
    signal.alarm(4)
    data=(sys.stdin.buffer.readline(1025) if action in ('status','scan','repair','fresh','drain','renew','wpa','open') else sys.stdin.buffer.read(1025))
    signal.alarm(0)
    if len(data)>1024:
        return 2
    # Current RBAC wire contract. The legacy direct adapter permits
    # older offline replays, never an unscoped live agent operation.
    request=json.loads(data)
    if action=='fresh' and not {'empty_proof','boot_ticket'}.intersection(request):
        return 2
    if action in ('drain','renew'):
        # The serialized endpoint accepts only a helper receipt. A digest
        # of public status fields alone never authenticates a live lease.
        if not (request.get('client_proof') and request.get('client_stamp')
                or request.get('lease_proof') and request.get('lease_stamp')):
            return 2
    if action=='dhcp':
        return 2
    if action in ('radio_off','leave') and not request.get('lease_stamp'):
        request.pop('lease_proof',None)
    fd=os.open('/var/run/ax101-control.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        reserve(fd)
        _control=fd
    except OSError as exc:
        print(json.dumps(dict(rc=16,stage='guard',reason='busy',errno=exc.errno)))
        return 0
    if action in ('wpa','open','leave','radio_on','radio_off'):
        # Supervise the actual ioctl from a process with matching credentials.
        # Only the fixed child runs ctypes, no user-controlled arguments.
        import select
        r,w=os.pipe()
        pid=os.fork()
        if pid:
            os.close(w)
            try:
                if not select.select([r],[],[],25)[0]:
                    try:
                        os.kill(pid,signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    print('{"rc":124,"stage":"ioctl_wait","reason":"timeout"}')
                else:
                    print(os.read(r,1024).decode('ascii') or '{"rc":125}')
            finally:
                os.close(r)
                reap(pid)
            return 0
        os.close(r)
        try:
            try:
                with open(os.devnull,'wb') as null:
                    os.dup2(null.fileno(),1)
                    os.dup2(null.fileno(),2)
                worker_lock(fd)
                args=request
                def interrupted():
                    return args.get('watch') is True and bool(select.select([0],[],[],0)[0])
                reply=perform(action,args,cancelled=interrupted)
                reply.setdefault('stage','ioctl')
            except OSError as exc:
                reply=dict(rc=125,stage='ioctl',errno=exc.errno,reason='exception')
            os.write(w,json.dumps(reply).encode('ascii'))
        finally:
            os._exit(0)
    if action in ('status','scan','repair','fresh','drain','renew') and request.get('watch') is True:
        import select
        def cancelled():
            # Only the lifetime of the pipe is used. No commands from it.
            return bool(select.select([0],[],[],0)[0])
        print(json.dumps(watched(action,request,cancelled)))
    elif (action=='repair' or action=='fresh' and {'empty_proof','boot_ticket'}.intersection(json.loads(data))
            or action in ('drain','renew') and {'client_proof','lease_proof'}.intersection(json.loads(data))):
        return 2
    else:
        print(json.dumps(perform(action,json.loads(data))))
    return 0

if __name__=='__main__':
    try:
        sys.exit(main())
    except Exception:
        sys.exit(125)
