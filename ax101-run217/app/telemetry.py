"""Bounded journaling and a second allow-list pass at the report boundary."""
import collections
import datetime
import errno
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat
import time
from axio import ip_issue,command,snapshot as decoded,access,V,usable
from priv import snapshot
from storage import private,write,read,load_guard,guarded,new_epoch

SYSTEM=Path('/var/opt/ax101')
ROOT=Path('/usr/local/lib/ax101')
CAP=256*1024
EVENTS=set('start stop boot kernel lease_pending lease_confirmed recovered renew_result sample call before_join before_auto before_dhcp dhcp_error failure ready cancelled save_failed notify probe health lost gap'.split())
CODES=set('wifi addr dhcp routes nwam meta kernel kstat pci smf dns boot'.split())
WORDS=set(('status scan open helper guard pfexec ioctl ioctl_wait ipadm dladm busy permission exception exit cooldown lease_retained leave wpa dhcp renew backoff addressing joining ready off checked unsaved '
           'scanned scan_failed conflict mismatch dhcp_timeout auth_timeout lost preserved unavailable '
           'renewed renew_requested renew_failed failed leave_failed join_failed internet portal_possible offline unknown other_route '
           'running stopped manual ok PermissionError OSError ValueError KeyError TypeError RuntimeError TimeoutExpired '
           'FileNotFoundError JSONDecodeError BlockingIOError AttributeError INIT PRE_BOUND INIT_REBOOT BOUND '
           'RENEWING REBINDING SELECTING REQUESTING DECLINING ADOPTING RELEASING INFORM_SENT INFORMATION UNKNOWN '
           'static missing disabled none online degraded maintenance uninitialized inaccessible tentative '
           'pci alive start context retry preinit retained irq_enable fw_fail rx_error tx_error link_down link_up '
           'retransmit timeout bad_address nvm_failure scan_error rfkill interrupt_error dma_stop system tray').split())
COUNTS=set(('rc op ms ipc_ms errno channel freq attempt err irq hw cause fh late stop dma busy vendor device sub '
            'ierrors oerrors ipackets opackets rbytes obytes norcvbuf noxmtbuf collisions '
            'dns_rc https_rc lan_rc skipped uptime boot_time').split())
BOOL=set('present wifi_seen link_seen abi historic local_ready ip route unconfirmed tentative managed associated pci_seen dns_configured'.split())
TEXT=set('phase stage reason action exc lease config security probe origin type service'.split())
SOURCES=['/kernel/drv/amd64/iwx','/kernel/firmware/iwx/iwx-so-a0-hr-b0-77',
         '/usr/local/libexec/ax101-wifi-priv','/usr/bin/ax101-report',
         '/lib/svc/manifest/site/ax101.xml']+[str(ROOT/x) for x in
         ('priv.py','axio.py','storage.py','controller.py','tray.py','telemetry.py','monitor','tray')]

EVENTS.update('launch activate power pause scan_begin scan_end candidate cooldown preference ui_error intent'.split())
WORDS.update(('autostart desktop primary secondary requested confirmed rejected driver software '
              'fresh cached stale cooldown selected disabled incompatible unavailable available '
              'unknown status mode show power_on power_off settings toggle invalid ipc gtk '
              'quiet visible paused allowed candidate missing route monitor folder report preference refresh check power_failed rescan '
              'join scan leave forget resume profile user timeout mismatch failed off on').split())
COUNTS.update({'count','level','age','delay','priority'})
TEXT.add('source')
BOOL.update({'running','manual','enabled','fresh','cached'})
SOURCES.extend(str(ROOT/x) for x in ('manager.py','desktop.py','widgets.py'))

EVENTS.update('switch survey radio associated'.split())
WORDS.update(('unreachable dns_down gateway_down temporary checking umac foreground survey '
              'recovery radio_off radio_on external auto cancelled unconfirmed').split())
COUNTS.update({'seq','age_ms','survey_phase'})
BOOL.update({'full','device_running','disabled'})
TEXT.update({'first','last'})
SOURCES.extend(str(ROOT/x) for x in ('reach.py','survey.py'))

WORDS.update({'portal','join_profile','join_open'})
COUNTS.update({'lease_dns_count','system_dns_count'})
BOOL.add('lease_dns_ok')
WORDS.update('drop drain cache radio route_context'.split())
BOOL.update({'port_valid','parked'})
COUNTS.update('mlme mgt_ticks mgt_expired mgt_resent mgt_rejected passes epoch started_ns rx_age_ms beacon missed probes losses hints uid published leaving rx_crc rx_bad tx_fail tx_code stops tl checking_radio home_ok loss_reason probe_reject dhcp_sent dhcp_recv dhcp_bad module'.split())
BOOL.update({'ack_address_match','client_attached','client_busy','client_unsafe'})
BOOL.update({'onlink','radio_lost','primary','ack_match','ack_router','classless','dns_supplied','dns_match'})
CODES.add('ack')
METRICS=set('ipackets opackets rbytes obytes ipackets64 opackets64 rbytes64 obytes64 ierrors oerrors norcvbuf noxmtbuf collisions'.split())
WORDS.update('alternate partial tls_error'.split())
COUNTS.update({'nss_ok','web_ok'})
WORDS.update('fw_fatal sta_remove fw_fault fw_recovery hw_fatal queue_disable'.split())
COUNTS.update('total burst cmd queues held sta fw fw_faults fault_cmd sta_errors fw_dead fw_burst fw_hold'.split())
COUNTS.update(METRICS|{p+'_'+m for p in ('link','iwx') for m in METRICS})

EVENTS.add('handover')
WORDS.update('route_wait route_refresh route_replace vacant_start detached_stop detached_empty radio_only client_unknown client_busy client_stop client_stopped'.split())
WORDS.update('source_start source_restored source_failed not_sent uncertain'.split())
EVENTS.update({'display','repair','probe_drop','join_stage','transfer'})
TEXT.update('primary_web backup_web gw_path neighbour subsystem lease_dns_error portal_error'.split())
WORDS.update(('iwx incomplete absent ambiguous protected resolved skipped unbound verified '
              'dns_route gateway_route service_route web_route gateway desktop no_resolver '
              'io nss bad_http resolver dns_reply direct_dns https tls certificate dhcpagent iwm arp '
              'issued repair recheck deferred refused exhausted repaired unverified association').split())
COUNTS.update(('probe_skipped ticket delivery_ms gui_ms measure_start_ms measure_end_ms attempted passed failed not_run '
               'direct_ok path_ok service_ok delta_ipackets delta_opackets delta_ierrors delta_oerrors '
               'delta_rbytes delta_obytes').split())
for slot in ('first','last','primary_web','backup_web'):
    COUNTS.add(slot+'_http')
    TEXT.add(slot+'_error')

TEXT.update({'object_state','object_kind','addr_form','radio_gate'})
BOOL.update({'carrier','interface_up','duplicate_flag','boot_bound','dad_pending',
             'addr_six','current_present','persistent_present','current_up_only','persistent_up_only'})
COUNTS.update({'wpa_ms','ticket_left_ms'})
WORDS.add('route_settle')
WORDS.update('down duplicate unspecified zero address zero_prefix address_prefix empty managed existing boot_wait vacant boot_bind boot_retry'.split())

EVENTS.update({'policy','command'})
BOOL.update({'sent','allowed','partial_read'})
TEXT.add('ip_issue')
WORDS.update('read_gap observed address_conflict observation_failed revoke startup'.split())
BOOL.update('auto switch pending blocked own_drop interface_up duplicate_flag carrier'.split())
COUNTS.update({'policy_rev','committed'})
WORDS.update('policy preflight pending blocked auto_off object_disabled switch notify'.split())

def flatten(state):
    from axio import admission
    net=state.get('net')
    row={k:v for k,v in state.items() if k in COUNTS|BOOL|TEXT}
    # Record only presence and match bits for the first-port decision.
    # Do not export the raw flags, address, interface label or agent ID.
    if state.get('object_kind')=='dhcp':
        current=state.get('object_current')
        persistent=state.get('object_persistent')
        row.update(current_present=current is not None,persistent_present=persistent is not None,
                   addr_six=current is not None and persistent is not None)
        if current is not None:
            row['current_up_only']=current=='U----'
        if persistent is not None:
            row['persistent_up_only']=persistent=='U--'
    row['radio_gate']=admission(state)
    row['ip_issue']=ip_issue(state)
    if state.get('survey'):
        m=state['survey']
        row.update(survey_phase=m.get('phase'),**{k:m[k] for k in
            ('age_ms','seq','count','full','disabled','device_running') if k in m})
    if 'signal' in state:
        row['level']={'very weak':1,'weak':2,'good':3,'very good':4,'excellent':5}.get(state['signal'],0)
        row['source']='driver' if state.get('freq') else 'unknown'
    if state.get('present') and state.get('abi',True):
        row.update(local_ready=usable(state),associated=bool(net),security=net[2] if net else 'none')
    for k,v in state.get('rcs',{}).items():
        if k in CODES:
            row[k+'_rc']=v
    return row

def clean(r):
    if not isinstance(r,dict) or not isinstance(r.get('event'),str) or r['event'] not in EVENTS:
        return {}
    if r['event']=='candidate':
        r={k:v for k,v in r.items() if k not in ('associated','radio_gate','local_ready','ip_issue')}
    out={'event':r['event']}
    for k,v in r.items():
        if k in BOOL and type(v) is bool:
            out[k]=v
        elif (k in COUNTS or k in {i+'_rc' for i in CODES}) and type(v) is int and -65536<=v<2**64:
            out[k]=v
        elif k in TEXT and isinstance(v,str) and v in WORDS:
            out[k]=v
        elif k in ('boot','network','instance','route_tag','resolver_tag','address_tag','gateway_tag','lease_tag','dns_tag','ack_tag','offered_dns_tag','fw_tag') and isinstance(v,str) and re.fullmatch('[a-f0-9]{12}',v):
            out[k]=v
        elif k in ('utc','mono') and type(v) in (float,int) and 0<=v<10**11:
            out[k]=round(v,3)
        elif k=='stamp' and isinstance(v,str) and re.fullmatch('[A-Z][a-z]{2} [ 0-3][0-9] [0-2][0-9]:[0-5][0-9]:[0-5][0-9]',v):
            out[k]=v
    return out

def boot_id(run=command):
    rc,v=run(['/usr/bin/kstat','-p','unix:0:system_misc:boot_time'],2)
    if not rc and v.split() and v.split()[-1].isdigit():
        return hashlib.sha256(v.split()[-1].encode()).hexdigest()[:12],int(v.split()[-1])
    return '000000000000',0

def safe_file(path,flags,mode,uid):
    fd=os.open(str(path),flags|os.O_NOFOLLOW|os.O_NONBLOCK,mode)
    st=os.fstat(fd)
    if (not stat.S_ISREG(st.st_mode) or st.st_uid!=uid or st.st_nlink!=1
            or stat.S_IMODE(st.st_mode)&~mode):
        os.close(fd)
        exc=PermissionError()
        exc.metadata=st
        raise exc
    return fd

class Journal:
    def __init__(self,path,system=False,boot=None):
        self.dir=Path(path)
        self.mode=0o644 if system else 0o600
        if not system:
            private(path)
        else:
            st=self.dir.lstat()
            if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o022:
                raise PermissionError()
        self.boot,self.epoch=boot or boot_id()
        self.instance=secrets.token_hex(6)
        self.source='system' if system else 'tray'
        self.dropped=0
        key=self.dir/'local.key'
        try:
            self.key=bytes.fromhex(read(key))
            if len(self.key)!=32:
                raise ValueError()
        except FileNotFoundError:
            self.key=secrets.token_bytes(32)
            try:
                write(key,self.key.hex())
            except OSError:
                # The filesystem may be full. Keep a process-local pseudonym
                # key and report the gap on the next successful append.
                self.dropped=1

    def __call__(self,event,**values):
        state=values.pop('state',{})
        subject=values.pop('subject',None)
        if event=='candidate' or state and set(state)=={'net'}:
            subject=subject or state.get('net')
            state={}
        row=flatten(state) if state else {}
        if subject:
            row['security']=subject[2]
            state=dict(state,net=subject)
        for name,field in (('network','net'),('address_tag','address'),('fw_tag','fw_file'),
                           ('route_tag','route_id'),('resolver_tag','resolver_id'),('gateway_tag','gateway'),('lease_tag','lease_id'),('dns_tag','dns_id'),
                           ('ack_tag','ack_id'),('offered_dns_tag','offered_dns_id')):
            if state and state.get(field):
                data=json.dumps([field,state[field]]).encode()
                row[name]=hmac.new(self.key,data,'sha256').hexdigest()[:12]
        if (self.source=='tray' and event in ('before_join','associated','ready','lost','power','scan_begin','scan_end')
                and os.uname().sysname=='SunOS'):
            from reach import packets
            try:
                row.update({name:v for name,(source,v) in packets().items()})
            except (OSError,ValueError):
                row['kstat_rc']=125
        row.update(values)
        row.update(event=event,origin=self.source,
                   boot='000000000000' if values.get('historic') else self.boot,instance=self.instance,
                   mono=time.monotonic(),utc=time.time(),skipped=self.dropped)
        data=(json.dumps(clean(row),sort_keys=True,separators=(',',':'))+'\n').encode()
        try:
            lock=safe_file(self.dir/'write.lock',os.O_CREAT|os.O_RDWR,0o600,os.getuid())
            try:
                fcntl.lockf(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                file='boots' if event=='boot' else 'events'
                p=self.dir/file
                if p.exists() and p.lstat().st_size+len(data)>CAP:
                    for n in range(3,0,-1):
                        old=self.dir/(file+('.'+str(n-1) if n>1 else ''))
                        if old.exists():
                            os.replace(old,self.dir/(file+'.'+str(n)))
                fd=safe_file(p,os.O_CREAT|os.O_WRONLY|os.O_APPEND,self.mode,os.getuid())
                try:
                    os.fchmod(fd,self.mode)
                    if os.write(fd,data)!=len(data):
                        raise OSError(errno.ENOSPC,'short write')
                finally:
                    os.close(fd)
            finally:
                os.close(lock)
            self.dropped=0
            return True
        except OSError:
            self.dropped+=1
            return False

def parse_kernel(line):
    # in.routed does not identify a WLAN here. Capture a timestamp
    # only, without destination, gateway, PID or any attribution to iwx.
    if ('nexthop is not directly connected' in line and
            re.search(r'\bin\.routed(?:\[[0-9]+\])?:',line)):
        return dict(phase='route_context',stamp=line[:15])
    if not re.search(r'\b(iwx0?|iwm|dhcpagent)\b',line):
        return {}
    if re.search(r'\biwx0?\b',line):
        for needle,code in [('fatal firmware error','fw_fatal'),('could not remove STA','sta_remove'),
                            ('hardware error','hw_fatal'),('could not disable Tx queue','queue_disable'),
                            ('ax220 fault ','fw_fault'),('ax220 recovery ','fw_recovery')]:
            if needle in line:
                data=dict(phase=code,stamp=line[:15])
                tail=line.partition(needle)[2]
                m=re.search(r'\(error ([0-9]{1,6})\)',tail)
                if m:
                    data['err']=int(m[1])
                if needle.startswith('ax220'):
                    for k,v in re.findall(r'\b(total|burst|cmd|epoch|uid|published|sta|queues|mlme|fw|err|held)=([0-9]{1,10})\b',tail):
                        data[k]=int(v)
                return data
    m=re.search(r'ax216 (alive|start|retry|context|preinit|retained|irq_enable|pci)\b',line)
    data={}
    if m:
        if 'RC4.148 ax216' in line:
            data['module']=148
        if 'RC2.145 ax216' in line:
            data['module']=145
        if 'RC3.146 ax216' in line:
            data['module']=146
        data['phase']=m[1]
        for k,v in re.findall(r'([a-z]+)=([0-9]{1,10})\b',line[m.end():]):
            if k in COUNTS:
                data[k]=int(v)
    else:
        for needle,code in [('could not load firmware','fw_fail'),('failed to load init firmware','fw_fail'),
                            ('firmware/NVM preinit failed','nvm_failure'),('retained resources','retained'),
                            ('timeout waiting for master','dma_stop'),('retransmit timer','retransmit'),
                            ('bad address','bad_address'),('link up','link_up'),('link down','link_down'),
                            ('scan failed','scan_error'),('radio is disabled','rfkill'),
                            ('interrupt failed','interrupt_error'),('timed out','timeout'),
                            ('rx error','rx_error'),('tx error','tx_error')]:
            if needle in line:
                data['phase']=code
                break
    if data:
        if data.get('phase')=='bad_address':
            # dhcpagent often mentions iwx0 as the affected interface.
            data['subsystem']=('dhcpagent' if re.search(r'\bdhcpagent\b',line) else
                               'iwm' if re.search(r'\biwm\b',line) else 'iwx')
            code=re.search(r'\b(?:error|errno)[ =]+([0-9]{1,5})\b',line)
            if code:
                data['errno']=int(code[1])
        data['stamp']=line[:15]
    return data

class Cursor:
    """Bounded, line-oriented, dev/inode cursor. Persist no raw log bytes."""
    cap=131072
    def __init__(self,j):
        self.j=j
        self.fd=None
        self.pos={}
        self.initial=True
        self.past=True
        self.gap=False
        self.dirty=False
        self.snapshot=None
        self.path=j.dir/'messages.offset' if hasattr(j,'dir') else None
        if self.path:
            try:
                p=json.loads(read(self.path))
                if (isinstance(p,dict) and p.get('id') and type(p.get('end')) is int
                        and 0<=p['end']<2**63 and isinstance(p.get('anchor'),str)):
                    self.pos=p
                else:
                    self.gap=True
            except FileNotFoundError:
                pass
            except (OSError,ValueError,TypeError):
                self.gap=True
        # Missing kstat is not evidence that a reboot occurred.
        self.new_boot=not self.pos or bool(j.epoch and self.pos.get('boot')!=j.epoch)
        if self.pos and not j.epoch:
            self.gap=True
        self.boundary=0

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd=None

    @staticmethod
    def ident(st):
        return '%d:%d'%(st.st_dev,st.st_ino)

    def anchor(self,n):
        return hmac.new(self.j.key,os.pread(self.fd,min(n,256),max(0,n-256)),'sha256').hexdigest()

    def checkpoint(self):
        if self.path and self.dirty:
            try:
                write(self.path,json.dumps(self.pos))
                self.dirty=False
            except OSError:
                self.gap=True

    def read(self,path):
        # Drain complete records remaining on the rotated descriptor first.
        if self.fd is not None:
            st=os.fstat(self.fd)
            try:
                named=os.stat(path,follow_symlinks=False)
            except FileNotFoundError:
                # logadm may rename before creating the successor. Retain
                # only one descriptor, including late writes to the old file.
                self.gap=True
                return self.read_batch(st)
            if self.ident(st)!=self.ident(named):
                if st.st_size>self.pos.get('end',0):
                    lines=self.read_batch(st)
                    if lines:
                        return lines
                    self.gap=True
                self.close()
        if self.fd is None:
            self.fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            st=os.fstat(self.fd)
            if not stat.S_ISREG(st.st_mode):
                self.close()
                raise OSError(errno.EINVAL,'messages')
            self.boundary=st.st_size if self.initial else 0
        return self.read_batch(os.fstat(self.fd))

    def read_batch(self,st):
        identity=self.ident(st)
        n=self.pos.get('end',0)
        if (self.pos.get('id')!=identity or n>st.st_size or
                self.pos.get('anchor')!=self.anchor(n)):
            if self.pos:
                self.gap=True
            n=max(0,st.st_size-self.cap) if self.initial else 0
            if n:
                self.gap=True
                if os.pread(self.fd,1,n-1)!=b'\n':
                    part=os.pread(self.fd,self.cap,n)
                    k=part.find(b'\n')
                    n+=k+1 if k>=0 else len(part)
        self.initial=False
        self.past=n<self.boundary
        buf=os.pread(self.fd,self.cap,n)
        count=buf.rfind(b'\n')+1
        data=buf[:count]
        if not count and len(buf)==self.cap:
            self.gap=True
            count=self.cap
        end=n+count
        epoch=self.j.epoch or self.pos.get('boot',0)
        now=dict(id=identity,end=end,boot=epoch,anchor=self.anchor(end))
        if now!=self.pos:
            self.dirty=True
            self.pos=now
        return data.decode(errors='replace')

    def emit(self,messages,bootlog=''):
        # Match only overlap between the initial two sources. Repeated lines
        # at different file offsets are distinct events.
        key=(self.pos.get('id'),self.pos.get('end'),hashlib.sha256(messages.encode()).digest())
        overlap=collections.Counter()
        if self.snapshot!=key:
            for line in messages.splitlines():
                event=parse_kernel(line)
                if event:
                    if bootlog:
                        overlap[line]+=1
                    if self.j('kernel',historic=self.past,**event) is False:
                        self.gap=True
            self.snapshot=key
        for line in bootlog.splitlines():
            if overlap[line]:
                overlap[line]-=1
            else:
                event=parse_kernel(line)
                if event and self.j('kernel',historic=True,**event) is False:
                    self.gap=True
        if self.gap and self.j('gap',kernel_rc=1) is not False:
            self.gap=False
        self.checkpoint()

def tail(path,cursor=None):
    if cursor is not None:
        return cursor.read(path)
    with open(path,'rb') as f:
        f.seek(max(0,os.fstat(f.fileno()).st_size-131072))
        return f.read(131072).decode(errors='replace')

def health(run=command):
    rc,v=run(['/usr/bin/kstat','-p','iwx:0:*:*','link:0:iwx0:*'],2)
    h={'kstat_rc':rc}
    for l in v.splitlines():
        p=l.split()
        if len(p)==2 and re.fullmatch('[0-9]{1,20}',p[1]):
            fields=p[0].split(':')
            key=fields[-1]
            if key in METRICS and len(fields)==4 and fields[0] in ('iwx','link'):
                h[fields[0]+'_'+key]=int(p[1])
                if fields[0]=='link' or key not in h:
                    h[key]=int(p[1])
    h['smf_rc'],v=run(['/usr/bin/svcs','-H','-o','state','svc:/site/ax101:default'],2)
    h['service']=v.strip()
    try:
        h['dns_configured']=bool(re.search('(?m)^\\s*nameserver\\s+',tail('/etc/resolv.conf')))
        h['dns_rc']=0
    except OSError:
        h['dns_rc']=1
    return h

def monitor():
    import signal
    import threading
    done=threading.Event()
    signal.signal(signal.SIGTERM,lambda *_:done.set())
    journal=Journal(SYSTEM,True)
    cursor=Cursor(journal)
    if cursor.new_boot:
        journal('boot',boot_time=journal.epoch)
    # First copy the kernel context. Never scan, renew, or initiate a join.
    rc,text=command(['/usr/sbin/dmesg'],3) if cursor.new_boot else (0,'')
    journal('start',kernel_rc=rc)
    previous=None
    tick=0
    while not done.is_set():
        try:
            messages=tail('/var/adm/messages',cursor)
            if rc<0:
                journal('health',kernel_rc=0)
                rc=0
        except OSError:
            cursor.close()
            messages=''
            if rc>=0 or tick%20==0:
                journal('gap',kernel_rc=1)
            rc=-1
        cursor.emit(messages,text)
        text=''
        if tick==0:
            pr,dev=command(['/usr/sbin/prtconf','-D'],4)
            journal('health',pci_rc=pr,pci_seen=bool(re.search('iwx|8086,54f0',dev,re.I)))
        s=snapshot()
        # The read-only system monitor cannot attest a user's transaction.
        s=dict(s,unconfirmed=True)
        s={k:v for k,v in s.items() if k not in ('rx_age_ms','beacon')}
        if s!=previous or tick%12==0:
            journal('sample',state=s)
        if tick%12==0 or (previous and (
                usable(previous) and not usable(s) or previous.get('present') and not s.get('present'))):
            journal('health',**health())
        previous=s
        tick+=1
        done.wait(5 if tick<36 else 15)
    cursor.close()
    journal('stop')

def history(folder,uid,mode,issues=None):
    def record(name,cause,st=None):
        if issues is not None and len(issues)<32:
            v=dict(source=folder.name,file=name,cause=cause,expected_uid=uid)
            if st:
                v.update(uid=st.st_uid,mode=oct(stat.S_IMODE(st.st_mode)),size=st.st_size,links=st.st_nlink)
            issues.append(v)
    try:
        st=folder.lstat()
        if (not stat.S_ISDIR(st.st_mode) or st.st_uid!=uid or st.st_mode & (0o077 if mode==0o600 else 0o022)
                or folder.resolve()!=folder.absolute()):
            record('directory','unsafe_directory',st)
            return [],1
    except FileNotFoundError:
        # A writer may have created the directory concurrently. Validate it
        # on the next run before reading any data from newly created files.
        st=None
    except OSError:
        record('directory','inaccessible')
        return [],1
    rows=[]
    bad=0
    missing=st is None
    for name in ('boots','events'):
        for suffix in ('.3','.2','.1',''):
            try:
                fd=safe_file(folder/(name+suffix),os.O_RDONLY,mode,uid)
                with os.fdopen(fd,'rb') as f:
                    if missing:
                        record(name+suffix,'directory_changed')
                        bad+=1
                        continue
                    if os.fstat(fd).st_size>CAP:
                        record(name+suffix,'size_limit',os.fstat(fd))
                        bad+=1
                        continue
                    for line in f:
                        try:
                            r=clean(json.loads(line)) if len(line)<4096 else {}
                            if r:
                                rows.append(r)
                            else:
                                bad+=1
                                record(name+suffix,'schema')
                        except (ValueError,TypeError,OverflowError,RecursionError):
                            record(name+suffix,'syntax')
                            bad+=1
            except FileNotFoundError:
                continue
            except OSError as e:
                try:
                    st=getattr(e,'metadata',None) or (folder/(name+suffix)).lstat()
                except OSError:
                    st=None
                cause=('uid' if st and st.st_uid!=uid else 'type' if st and not stat.S_ISREG(st.st_mode)
                       else 'links' if st and st.st_nlink!=1 else 'mode' if st and stat.S_IMODE(st.st_mode)&~mode
                       else 'access')
                record(name+suffix,'metadata_or_errno_'+str(e.errno or 0)+'_'+cause,st)
                bad+=1
    return rows,bad

def identity(p):
    try:
        with open(p,'rb') as f:
            data=f.read(4194304)
            return hashlib.sha256(data).hexdigest() if not f.read(1) else 'oversized'
    except OSError:
        return 'unavailable'

def observations(valid,epoch):
    """First observations only. Never combine clocks in an elapsed time."""
    found={}
    if not epoch:
        return found
    for r in sorted(valid,key=lambda r:r.get('mono',0)):
        if 'mono' not in r or 'utc' not in r or r.get('historic'):
            continue
        def first(key):
            delta=round(r['utc']-epoch,3)
            found.setdefault(key,[r['mono'],delta if delta>=0 else None])
        e=r.get('event')
        if r.get('origin')=='system':
            if e=='start':
                first('smf_monitor')
            if e=='kernel' and r.get('phase')=='alive':
                first('alive_logged')
            if e=='sample' and r.get('present'):
                first('iwx0_seen')
            continue
        if r.get('origin')!='tray':
            continue
        key={'start':'tray','launch':'launcher','before_auto':'auto',
             'scan_begin':'scan_start','scan_end':'scan_end','candidate':'selection',
             'before_join':'join','associated':'port_valid','before_dhcp':'dhcp',
             'lease_confirmed':'lease_confirmed','ready':'local_ready'}.get(e)
        if key:
            first(key)
        if e=='probe' and r.get('probe')=='internet':
            first('ordinary_https' if 'service_ok' in r else 'https_204')
            if r.get('service_ok'):
                first('https_204')
        if r.get('ip') and r.get('ack_match'):
            first('address_matches_ack')
            if r.get('route') and r.get('onlink'):
                first('route_matches_ack')
            if r.get('dns_match'):
                first('resolver_overlap')
    return found

def allow_probe(home):
    # Read-only. Do not create profile directories while generating reports.
    from storage import held,hold_path
    folder=home/'.config/ax101-wifi/run216'
    try:
        if folder.resolve()!=folder.absolute() or held(hold_path(folder,'external')):
            return False
        def prefs(filename):
            try:
                v=json.loads(read(folder/filename))
                if not isinstance(v,dict) or not all(type(x)==bool for x in v.values()):
                    raise ValueError()
                return v
            except FileNotFoundError:
                return None
        external=prefs('reach217.prefs')
        tray=prefs('tray143.prefs')
        return (external is None or set(external)=={'external','switch'} and external['external']) and (
                tray is None or tray.get('enabled',True))
    except (ValueError,OSError,TypeError,RuntimeError):
        return False

def path_state(s,result):
    """Explain one observation without exporting addresses or network names."""
    if not s.get('present') or not s.get('abi',True):
        local='observation_failed'
    elif s.get('managed'):
        local='manager_unknown' if s.get('rcs',{}).get('nwam') else 'managed'
    elif ip_issue(s):
        local=ip_issue(s)
    elif s.get('config') not in ('missing','dhcp'):
        local='address_conflict'
    elif (s.get('survey') or {}).get('disabled'):
        local='radio'
    elif not s.get('net') and s.get('object_state')=='inaccessible':
        local='no_carrier'
    elif not s.get('net') and s.get('object_state')=='down' and s.get('lease') in ('INIT_REBOOT','SELECTING'):
        local='waiting_link'
    elif (not s.get('net') or not s.get('port_valid',True) or s.get('checking_radio')
          or s.get('fw_dead') or s.get('fw_hold') or s.get('leaving')
          or (s.get('survey') or {}).get('disabled')):
        local='radio'
    elif s.get('tentative'):
        local='tentative'
    elif not s.get('ip'):
        local='no_address'
    elif s.get('ack_address_match') is False:
        local='wrong_address'
    elif not s.get('route'):
        local='no_route'
    elif s.get('ack_rc') or not s.get('ack_id'):
        local='ack_unavailable'
    elif not s.get('ack_match') or not s.get('onlink'):
        local='route_ack_mismatch'
    else:
        local='ready' if usable(s) else 'unconfirmed'
    external='not_measured'
    if result and result.get('reason')=='stale':
        external='stale'
    elif result and local=='ready':
        status=result.get('probe')
        external=status if status in ('internet','unknown','gateway_down','dns_down','partial',
                'other_route','tls_error','unreachable','portal','portal_possible') else 'unknown'
        if external=='dns_down' and result.get('direct_ok') and not result.get('nss_ok'):
            external='nss_failed'
        elif external in ('partial','unknown') and result.get('service_ok') and not result.get('web_ok'):
            external='web_unconfirmed'
    info=clean(dict(event='sample',epoch=s.get('epoch'),started_ns=s.get('started_ns')))
    measurement=('skipped' if result is None or result.get('probe')=='offline' else
                 'error' if result.get('reason') in ('exception','timeout','stale','no_resolver')
                 or result.get('probe')=='unknown' else 'completed')
    counts={k:v for k,v in (result or {}).items() if k in ('attempted','failed','not_run','passed')
            and type(v) is int and 0<=v<=4}
    return dict(local=local,external=external,measurement=measurement,**counts,
                **{k:v for k,v in info.items() if k!='event'})

def report(home,probe=False,system=SYSTEM,run=command):
    boot,epoch=boot_id(run)
    issues=[]
    a,ea=history(system,0,0o644,issues)
    b,eb=history(home/'.local/share/ax101-216',os.getuid(),0o600,issues)
    current,ec=history(home/'.local/share/ax101-217',os.getuid(),0o600,issues) if os.path.lexists(home/'.local/share/ax101-217') else ([],0)
    fresh=sum(r.get('boot')==boot and epoch!=0 for r in current)
    b+=current
    eb+=ec
    timeline=sorted(a+b,key=lambda r:r.get('utc',0))
    from storage import proven
    s=snapshot(run) if run is command else decoded(run)
    try:
        g=load_guard(home/'.config/ax101-wifi/run216/lease-pending')
        if 'epoch' in s:
            if not proven(g,s,boot):
                s=dict(s,unconfirmed=True)
        elif guarded(g,s) and not (usable(s) and s['lease']=='BOUND' and new_epoch(g,s)):
            s=dict(s,unconfirmed=True)
    except (OSError,ValueError):
        s=dict(s,unconfirmed=True)
    try:
        from survey import meta
        s=dict(s,survey=meta())
    except (OSError,ValueError,AttributeError):
        if run is command:
            s.update(survey=None,abi=False,present=False)
    lines=['AX101 RUN217 / Tray '+V,
           'Legacy history includes Tray 1.4.3 RC2 and earlier. Current records use ax101-217.',
           'reader_uid=%d home_owned=%s tray217=%d current_boot_tray217=%d'%(
               os.getuid(),home.stat().st_uid==os.getuid(),len(current),fresh),
           'READ_ERRORS '+json.dumps(issues,sort_keys=True),
           'LOCAL_WIFI='+('confirmed' if usable(s) else 'unconfirmed'),
           'EXTERNAL=see PROBES. No inference from local lease.',
           'historic=true and boot=000000000000 mean original boot unknown.','UTC '+datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'boot='+boot+' epoch='+str(epoch),
           'SUMMARY system=%d tray=%d rejected=%d'%(len(a),len(b),ea+eb),
           'No boot-time coverage guarantee before SMF. Kernel lines may predate this boot.',
           'Missing sources may indicate denied access, rotation or unsupported commands.',
           'SYSTEM='+('available' if a else 'unavailable'),'TRAY='+('available' if fresh else 'historical_only' if b else 'unavailable'),
           'CURRENT '+json.dumps(clean(dict(event='sample',**flatten(s))),sort_keys=True),
           'HEALTH '+json.dumps(clean(dict(event='health',**health(run))),sort_keys=True),
           'VERSIONS / SHA256']
    for p in SOURCES:
        lines.append(identity(p)+'  '+p)
    rc,k=run(['/usr/bin/uname','-v'],2)
    lines.append('kernel '+(k.strip() if re.fullmatch('illumos-[0-9a-f]{8,40}',k.strip()) else 'unavailable'))
    for label,events,limit in [('BOOTS',('boot',),12),('LAST SUCCESS / ERRORS',('failure','ready','dhcp_error','renew_result','gap','save_failed','cancelled'),45),
                              ('KERNEL',('kernel',),150),('TIMELINE',EVENTS,2400)]:
        lines.append(label)
        lines.extend(json.dumps(x,sort_keys=True) for x in [r for r in timeline if r['event'] in events][-limit:])
    # Bounded summary of this boot. Do not mix earlier starts with this association.
    valid=[r for r in timeline if epoch and r.get('boot')==boot and not r.get('historic')]
    lines.append('THIS BOOT / OBSERVATIONS')
    for e in ('boot','start','launch','before_auto','before_join','associated',
              'before_dhcp','lease_confirmed','ready','probe','scan_end','switch'):
        found=[r for r in valid if r.get('event')==e]
        if found:
            first,last=found[0],found[-1]
            lines.append('%s n=%d first_mono=%s last_mono=%s last_ms=%s'%(
                e,len(found),first.get('mono'),last.get('mono'),last.get('ms')))
    lines.append('First observations [mono, UTC minus boot epoch in seconds]. Independent observations, not one operation. Kernel stamps may predate capture.')
    lines.append('OBSERVED '+json.dumps(observations(valid,epoch),sort_keys=True))
    lines.append('RC3 stages in monotonic seconds by boot / Tray / op. Missing stages were not observed.')
    times={}
    for r in sorted(valid,key=lambda r:r.get('mono',0)):
        if r.get('origin')!='tray' or 'op' not in r or 'mono' not in r:
            continue
        key=(r.get('instance'),r['op'])
        if r['event'] in ('scan_begin','scan_end','before_join','associated','before_dhcp','lease_confirmed','ready','failure'):
            times.setdefault(key,{})[r['event']]=r['mono']
    for (instance,op),vals in list(times.items())[-64:]:
        lines.append('STAGES '+json.dumps(dict(instance=instance,op=op,**vals)))
    if probe and run is command:
        probe=allow_probe(home)
    if probe:
        result=access(s,run)
        if run is command:
            from reach import identity as connection_key
            after=snapshot()
            if connection_key(after)!=connection_key(s) or not usable(after):
                result=dict(probe='unknown')
    lines.append('PATH_STATE '+json.dumps(path_state(s,result if probe else None),sort_keys=True))
    if s.get('started_ns') and 'epoch' in s:
        rows=[r for r in valid if r.get('origin')=='tray' and 'op' in r and
              r.get('started_ns')==s['started_ns'] and r.get('epoch')==s['epoch'] and
              r['event'] in ('associated','before_dhcp','lease_confirmed','handover','ready',
                             'failure','renew_result','repair','dhcp_error','scan_end','probe')]
        lines.extend('CURRENT_ATTEMPT '+json.dumps(r,sort_keys=True) for r in rows[-32:])
    lines.append('PROBES '+(json.dumps(result) if probe else 'not requested (offline safe)'))
    name='AX101-REPORT-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'-'+secrets.token_hex(3)+'.txt'
    path=home/name
    fd=os.open(str(path),os.O_CREAT|os.O_WRONLY|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            f.write('\n'.join(lines)+'\n')
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        path.unlink()
        raise
    return path

if __name__=='__main__':
    import sys
    if sys.argv[1:]==['monitor'] and os.getuid()==0:
        monitor()
    elif sys.argv[1:] in ([],['--probe']):
        # Report in the actual desktop account even if launched via su.
        import pwd
        if os.getuid()==0:
            user=pwd.getpwnam('admin')
            if not user.pw_uid:
                sys.exit(2)
            os.setgroups([])
            os.setgid(user.pw_gid)
            os.setuid(user.pw_uid)
            os.chdir('/')
        home=Path(pwd.getpwuid(os.getuid()).pw_dir).resolve()
        if home.stat().st_uid!=os.getuid():
            sys.exit('unsafe home')
        os.environ['HOME']=str(home)
        os.umask(0o077)
        print(report(home,len(sys.argv)>1))
    else:
        sys.exit(2)
