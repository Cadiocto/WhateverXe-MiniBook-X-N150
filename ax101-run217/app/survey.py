"""AX217/v1. Read-only telemetry and a closed vocabulary of active properties."""
import ctypes as C
import re
import time
from axio import target

def read(name):
    if not re.fullmatch(r'(?:_ax220_fault|_ax219_join|_ax217_(scan|ap[0-4][0-9])|_ax218_(health|io))',name):
        raise ValueError()
    lib=C.CDLL('libdladm.so.1')
    handle=C.c_void_p()
    link=C.c_uint32()
    lib.dladm_open.argtypes=[C.POINTER(C.c_void_p)]
    lib.dladm_name2info.argtypes=[C.c_void_p,C.c_char_p,C.POINTER(C.c_uint32),
                                 C.c_void_p,C.c_void_p,C.c_void_p]
    lib.dladm_get_linkprop.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_char_p,
                                    C.POINTER(C.c_char_p),C.POINTER(C.c_uint)]
    lib.dladm_close.argtypes=[C.c_void_p]
    lib.dladm_close.restype=None
    if lib.dladm_open(C.byref(handle)):
        raise OSError()
    try:
        if lib.dladm_name2info(handle,b'iwx0',C.byref(link),None,None,None):
            raise OSError()
        buf=C.create_string_buffer(129)
        v=(C.c_char_p*1)(C.cast(buf,C.c_char_p))
        count=C.c_uint(1)
        if lib.dladm_get_linkprop(handle,link,1,name.encode(),v,C.byref(count)) or count.value!=1:
            raise OSError()
        return buf.value.decode('ascii')
    finally:
        lib.dladm_close(handle)

def health(get=read,io=False):
    fields=('rx_crc rx_bad tx_fail tx_code stops dma probe_reject home_ok loss_reason checking_radio' if io else
            'epoch rx_age_ms beacon missed probes losses hints uid published leaving started_ns').split()
    raw=get('_ax218_io' if io else '_ax218_health')
    if not re.fullmatch('145(?:-[0-9]{1,19}){%d}'%len(fields),raw):
        raise ValueError('driver version')
    r=dict(zip(fields,map(int,raw.split('-')[1:])))
    if (any(v>=2**32 for k,v in r.items() if k!='started_ns') or
            r.get('checking_radio',0)>2 or r.get('loss_reason',0)>3 or
            r.get('uid',0)>3 or r.get('published',0)>1 or r.get('leaving',0)>1
            or r.get('rx_age_ms',0)>86400000 or r.get('started_ns',0)>=2**63):
        raise ValueError('driver fields')
    return r

def fault(get=read):
    raw=get('_ax220_fault')
    if not re.fullmatch(r'148(?:-[0-9]{1,10}){3}-[01]-[0-9]{1,10}-[01]',raw):
        raise ValueError('fault ABI')
    keys='fw_faults fault_cmd sta_errors fw_dead fw_burst fw_hold'.split()
    d=dict(zip(keys,map(int,raw.split('-')[1:])))
    if any(v>=2**32 for v in d.values()):
        raise ValueError('fault bounds')
    return d

def admission(get=read):
    raw=get('_ax219_join')
    if not re.fullmatch(r'146-[0-4]-[01]-[01]-[0-5](?:-[0-9]{1,10}){4}',raw):
        raise ValueError('join ABI')
    keys='mlme port_valid parked mgt_ticks mgt_expired mgt_resent mgt_rejected passes'.split()
    d=dict(zip(keys,map(int,raw.split('-')[1:])))
    if any(v>=2**32 for v in d.values()) or (d['port_valid'] and d['mlme']!=4):
        raise ValueError('join bounds')
    for k in ('port_valid','parked'):
        d[k]=bool(d[k])
    return d

def meta(get=read):
    raw=get('_ax217_scan')
    if not re.fullmatch(r'1-[0-9]{1,10}-[0-4]-[0-9]{1,2}-[01]-[01]-[0-9]{1,8}-[01]',raw):
        raise ValueError('ABI')
    _,seq,phase,count,full,off,age,running=map(int,raw.split('-'))
    if count>48 or seq>=2**32:
        raise ValueError('bounds')
    return dict(seq=seq,phase=phase,count=count,full=bool(full),disabled=bool(off),
                age_ms=age,device_running=bool(running))

def record(raw,seq):
    if not re.fullmatch(r'[0-9]{1,10}-[0-9]{1,3}-[0-9]{4}-[0-9]{1,3}-[012]-[0-9a-f]{14,76}',raw):
        raise ValueError()
    parts=raw.split('-')
    gen,ch,freq,rssi,sec=map(int,parts[:5])
    if gen!=seq or rssi>100 or not 1<=ch<=196:
        raise ValueError()
    if ch<=14 and freq==(2484 if ch==14 else 2407+5*ch):
        band=2
    elif ch>=32 and freq==5000+5*ch:
        band=5
    else:
        raise ValueError()
    data=bytes.fromhex(parts[-1])
    try:
        net=target(data[6:].decode('utf-8'),data[:6].hex(':'),'wpa' if sec else 'none')
    except ValueError:
        return None
    if sec==2:
        net[2]='unknown'
    signal=('very weak','weak','good','very good','excellent')[min(4,rssi//20)]
    return dict(net=net,psk=sec==1,signal=signal,band=band,channel=ch,freq=freq,speed='',strength=rssi)

def scan(prop,get=read,clock=time.monotonic,pause=time.sleep,cancelled=lambda:False):
    def result(rc,source,aps=None,**meta):
        return dict(rc=rc,stage='survey',source=source,aps=aps or [],**meta)
    start=clock()
    try:
        old=meta(get)
        if cancelled():
            return result(125,'cancelled')
        if old['disabled'] or not old['device_running']:
            return result(16,'unavailable')
        if old['phase'] not in (1,4):
            rc=prop(b'_ax217_action',b'v1-start')
            if rc:
                return result(rc,'busy')
        seq=(old['seq']+(old['phase'] not in (1,4)))%2**32
        while True:
            m=meta(get)
            if m['seq']!=seq or m['disabled'] or not m['device_running']:
                return result(16,'stale')
            if m['phase']!=1:
                break
            if cancelled():
                prop(b'_ax217_action',b'v1-abort')
                return result(125,'cancelled')
            if m['age_ms']>=15000 or clock()-start>=15:
                prop(b'_ax217_action',b'v1-abort')
                return result(124,'timeout')
            pause(.2)
        if m['phase']!=2 or m['age_ms']>=18000:
            return result(5,'failed')
        aps=[]
        for i in range(m['count']):
            if cancelled():
                return result(125,'cancelled')
            a=record(get('_ax217_ap%02d'%i),seq)
            if a:
                aps.append(a)
        end=meta(get)
        if (end['seq']!=seq or end['phase']!=2 or end['disabled'] or not end['device_running']
                or end['age_ms']>=18000 or end['count']!=m['count'] or end['full']!=m['full']):
            return result(16,'stale')
        return result(0,'umac',aps,seq=seq,age_ms=end['age_ms'],full=m['full'])
    except (OSError,ValueError,AttributeError):
        return result(95,'unavailable')

# illumos-gate c893fd03ad8b, libdlwlan.h. The CLI prints both AN and GN as
# "n", but dladm_wlan_scan exposes the actual channel and PHY family.
class WlanAttr(C.Structure):
    _fields_=[('valid',C.c_uint32),('ssid',C.c_char*33),('bssid',C.c_uint8*6),
              ('security',C.c_int),('signal',C.c_int),('mode',C.c_int),
              ('speed',C.c_uint32),('auth',C.c_int),('bss',C.c_int),('channel',C.c_uint32)]

def from_wlan(a):
    if (a.valid&0x87)!=0x87 or a.bss!=1:
        return None
    sec={1:'none',2:'wep',3:'wpa'}.get(a.security,'unknown')
    try:
        net=target(a.ssid.decode('utf-8'),bytes(a.bssid).hex(':'),'none')
    except ValueError:
        return None
    net[2]=sec
    signal={1:'very weak',2:'weak',3:'good',4:'very good',5:'excellent'}
    ap=dict(net=net,psk=sec=='wpa',signal=signal.get(a.signal,'') if a.valid&8 else '',speed='',band=None)
    ch=a.channel
    if a.valid&0x110==0x110:
        if a.mode in (2,3,4) and 1<=ch<=14:
            ap.update(channel=ch,freq=2484 if ch==14 else 2407+5*ch,band=2)
        elif a.mode in (1,5) and 32<=ch<=177:
            ap.update(channel=ch,freq=5000+5*ch,band=5)
    return ap

def foreground(cancelled):
    # Return None only BEFORE issuing WL_SCAN, to allow a single CLI fallback.
    aps={}
    try:
        lib=C.CDLL('libdladm.so.1')
        handle=C.c_void_p()
        link=C.c_uint32()
        callback=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(WlanAttr))
        @callback
        def receive(arg,ptr):
            try:
                ap=from_wlan(ptr.contents)
                if ap:
                    aps[tuple(ap['net'])]=ap
                return int(len(aps)<256)
            except Exception:
                failure.append(True)
                return 0
        lib.dladm_open.argtypes=[C.POINTER(C.c_void_p)]
        lib.dladm_name2info.argtypes=[C.c_void_p,C.c_char_p,C.POINTER(C.c_uint32),
                                     C.c_void_p,C.c_void_p,C.c_void_p]
        lib.dladm_close.argtypes=[C.c_void_p]
        lib.dladm_close.restype=None
        lib.dladm_wlan_scan.argtypes=[C.c_void_p,C.c_uint32,C.c_void_p,callback]
        lib.dladm_wlan_scan.restype=C.c_int
    except (AttributeError,OSError,MemoryError):
        return None
    if lib.dladm_open(C.byref(handle)):
        return None
    try:
        if lib.dladm_name2info(handle,b'iwx0',C.byref(link),None,None,None):
            return None
        failure=[]
        if cancelled():
            return dict(rc=125,source='cancelled',stage='guard',aps=[])
        rc=lib.dladm_wlan_scan(handle,link,None,receive)
        if failure or cancelled():
            rc=125
        return dict(rc=rc,stage='dladm',source='foreground',
                    aps=[] if rc else list(aps.values()),full=len(aps)>=256)
    finally:
        lib.dladm_close(handle)
