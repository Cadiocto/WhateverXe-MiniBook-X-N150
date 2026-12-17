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
from axio import command,snapshot,access,V
from storage import private,write,read

SYSTEM=Path('/var/opt/ax101')
ROOT=Path('/usr/local/lib/ax101')
CAP=256*1024
EVENTS=set('start stop boot kernel sample call before_join before_auto before_dhcp dhcp_error failure ready cancelled save_failed notify probe health lost gap'.split())
CODES=set('wifi addr dhcp routes nwam meta kernel kstat pci smf dns boot'.split())
WORDS=set(('status scan open leave wpa dhcp renew backoff addressing joining ready off checked unsaved '
           'scanned scan_failed conflict mismatch dhcp_timeout auth_timeout lost preserved unavailable '
           'renewed renew_requested renew_failed failed leave_failed join_failed internet portal_possible offline unknown other_route '
           'running stopped manual ok PermissionError OSError ValueError KeyError TypeError RuntimeError TimeoutExpired '
           'FileNotFoundError JSONDecodeError BlockingIOError AttributeError INIT PRE_BOUND INIT_REBOOT BOUND '
           'RENEWING REBINDING SELECTING REQUESTING DECLINING ADOPTING RELEASING INFORM_SENT INFORMATION UNKNOWN '
           'static missing disabled none online degraded maintenance uninitialized inaccessible tentative '
           'pci alive start context retry preinit retained irq_enable fw_fail rx_error tx_error link_down link_up '
           'retransmit timeout bad_address nvm_failure scan_error rfkill interrupt_error dma_stop system tray').split())
COUNTS=set(('rc op ms channel freq attempt err irq hw cause fh late stop dma busy vendor device sub '
            'ierrors oerrors ipackets opackets rbytes obytes norcvbuf noxmtbuf collisions '
            'dns_rc https_rc lan_rc skipped uptime boot_time').split())
BOOL=set('present ip route unconfirmed tentative managed associated pci_seen dns_configured'.split())
TEXT=set('phase action exc lease config security probe origin type service'.split())
SOURCES=['/kernel/drv/amd64/iwx','/kernel/firmware/iwx/iwx-so-a0-hr-b0-77',
         '/usr/local/libexec/ax101-wifi-priv','/usr/bin/ax101-report',
         '/lib/svc/manifest/site/ax101.xml']+[str(ROOT/x) for x in
         ('priv.py','axio.py','storage.py','controller.py','tray.py','telemetry.py','monitor','tray')]

def flatten(state):
    net=state.get('net')
    row={k:v for k,v in state.items() if k in COUNTS|BOOL|TEXT}
    row.update(associated=bool(net),security=net[2] if net else 'none')
    for k,v in state.get('rcs',{}).items():
        if k in CODES:
            row[k+'_rc']=v
    return row

def clean(r):
    if not isinstance(r,dict) or not isinstance(r.get('event'),str) or r['event'] not in EVENTS:
        return {}
    out={'event':r['event']}
    for k,v in r.items():
        if k in BOOL and type(v) is bool:
            out[k]=v
        elif (k in COUNTS or k in {i+'_rc' for i in CODES}) and type(v) is int and -65536<=v<2**64:
            out[k]=v
        elif k in TEXT and isinstance(v,str) and v in WORDS:
            out[k]=v
        elif k in ('boot','network','instance','address_tag','gateway_tag','lease_tag') and isinstance(v,str) and re.fullmatch('[a-f0-9]{12}',v):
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
        raise PermissionError()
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
        row=flatten(state) if state else {}
        for name,field in (('network','net'),('address_tag','address'),
                           ('gateway_tag','gateway'),('lease_tag','lease_id')):
            if state and state.get(field):
                data=json.dumps([field,state[field]]).encode()
                row[name]=hmac.new(self.key,data,'sha256').hexdigest()[:12]
        row.update(values)
        row.update(event=event,origin=self.source,boot=self.boot,instance=self.instance,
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
        except OSError:
            self.dropped+=1

def parse_kernel(line):
    if not re.search(r'\b(iwx0?|iwm|dhcpagent)\b',line):
        return {}
    m=re.search(r'ax216 (alive|start|retry|context|preinit|retained|irq_enable|pci)\b',line)
    data={}
    if m:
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
        data['stamp']=line[:15]
    return data

def tail(path):
    with open(path,'rb') as f:
        f.seek(max(0,os.fstat(f.fileno()).st_size-131072))
        return f.read(131072).decode(errors='replace')

def health(run=command):
    rc,v=run(['/usr/bin/kstat','-p','iwx:0:*:*','link:0:iwx0:*'],2)
    h={'kstat_rc':rc}
    for l in v.splitlines():
        p=l.split()
        if len(p)==2 and p[0].split(':')[-1] in COUNTS and re.fullmatch('[0-9]{1,20}',p[1]):
            h[p[0].split(':')[-1]]=int(p[1])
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
    journal('boot',boot_time=journal.epoch)
    # First copy the kernel context. Never scan, renew, or initiate a join.
    rc,text=command(['/usr/sbin/dmesg'],3)
    journal('start',kernel_rc=rc)
    seen=collections.deque(maxlen=1024)
    previous=None
    tick=0
    while not done.is_set():
        try:
            messages=tail('/var/adm/messages')
            if rc<0:
                journal('health',kernel_rc=0)
                rc=0
        except OSError:
            messages=''
            if rc>=0 or tick%20==0:
                journal('gap',kernel_rc=1)
            rc=-1
        for line in (messages+'\n'+text).splitlines():
            event=parse_kernel(line)
            if event:
                ident=hashlib.sha256(line.encode()).digest()
                if ident not in seen:
                    seen.append(ident)
                    journal('kernel',**event)
        text=''
        if tick==0:
            pr,dev=command(['/usr/sbin/prtconf','-D'],4)
            journal('health',pci_rc=pr,pci_seen=bool(re.search('iwx|8086,54f0',dev,re.I)))
        s=snapshot()
        if s!=previous or tick%12==0:
            journal('sample',state=s)
        if tick%12==0:
            journal('health',**health())
        previous=s
        tick+=1
        done.wait(5 if tick<36 else 15)
    journal('stop')

def history(folder,uid,mode):
    rows=[]
    bad=0
    for name in ('boots','events'):
        for suffix in ('.3','.2','.1',''):
            try:
                fd=safe_file(folder/(name+suffix),os.O_RDONLY,mode,uid)
                with os.fdopen(fd,'rb') as f:
                    if os.fstat(fd).st_size>CAP:
                        bad+=1
                        continue
                    for line in f:
                        try:
                            r=clean(json.loads(line)) if len(line)<4096 else {}
                            if r:
                                rows.append(r)
                            else:
                                bad+=1
                        except (ValueError,TypeError,OverflowError,RecursionError):
                            bad+=1
            except FileNotFoundError:
                continue
            except OSError:
                bad+=1
    return rows,bad

def identity(p):
    try:
        with open(p,'rb') as f:
            data=f.read(4194304)
            return hashlib.sha256(data).hexdigest() if not f.read(1) else 'oversized'
    except OSError:
        return 'unavailable'

def report(home,probe=False,system=SYSTEM,run=command):
    boot,epoch=boot_id(run)
    a,ea=history(system,0,0o644)
    b,eb=history(home/'.local/share/ax101-216',os.getuid(),0o600)
    timeline=sorted(a+b,key=lambda r:r.get('utc',0))
    s=snapshot(run)
    lines=['AX101 RUN216 / Tray '+V,'UTC '+datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'boot='+boot+' epoch='+str(epoch),
           'SUMMARY system=%d tray=%d rejected=%d'%(len(a),len(b),ea+eb),
           'No boot-time coverage guarantee before SMF. Kernel lines may predate this boot.',
           'Missing sources may indicate denied access, rotation or unsupported commands.',
           'SYSTEM='+('available' if a else 'unavailable'),'TRAY='+('available' if b else 'unavailable'),
           'CURRENT '+json.dumps(clean(dict(event='sample',**flatten(s))),sort_keys=True),
           'HEALTH '+json.dumps(clean(dict(event='health',**health(run))),sort_keys=True),
           'VERSIONS / SHA256']
    for p in SOURCES:
        lines.append(identity(p)+'  '+p)
    rc,k=run(['/usr/bin/uname','-v'],2)
    lines.append('kernel '+(k.strip() if re.fullmatch('illumos-[0-9a-f]{8,40}',k.strip()) else 'unavailable'))
    for label,events,limit in [('BOOTS',('boot',),12),('LAST SUCCESS / ERRORS',('failure','ready','dhcp_error','gap','save_failed','cancelled'),45),
                              ('KERNEL',('kernel',),150),('TIMELINE',EVENTS,2400)]:
        lines.append(label)
        lines.extend(json.dumps(x,sort_keys=True) for x in [r for r in timeline if r['event'] in events][-limit:])
    lines.append('PROBES '+(json.dumps(access(s,run)) if probe else 'not requested (offline safe)'))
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
        print(report(Path.home(),len(sys.argv)>1))
    else:
        sys.exit(2)
