"""Private, same-account desktop activation without command or key transport."""
import fcntl
import json
import os
from pathlib import Path
import stat
import time
from storage import private,read,write,profile_policy,held,hold_path
import threading
from telemetry import safe_file

AUTO='.config/autostart/ax101-wifi-tray.desktop'
EXEC='/usr/local/lib/ax101/tray'

def entry(startup=False,disabled=False):
    return ('[Desktop Entry]\nType=Application\nVersion=1.0\nName=AX101 Wi-Fi\n'
            'Comment=Сети Wi-Fi и диагностика Intel AX101\nIcon=network-wireless\n'
            'Terminal=false\nStartupNotify=false\nExec='+EXEC+
            (' --autostart' if startup else ' --show')+'\n'+
            ('Hidden=true\n' if disabled else ''))

def autostart(home,value=None):
    f=home/AUTO
    st=f.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1
            or st.st_mode&0o022 or f.resolve()!=f or st.st_size>2048):
        raise PermissionError()
    data=f.read_bytes()
    if data not in (entry(True).encode(),entry(True,True).encode()):
        raise ValueError('autostart modified')
    if value is not None:
        write(f,entry(True,not value),stat.S_IMODE(st.st_mode))
        return value
    return data==entry(True).encode()

class Settings:
    defaults=dict(enabled=True,auto=True,refresh=True,notify=True,remember=True)
    def __init__(self,profiles):
        self.lock=threading.Lock()
        self.dir=profiles.new
        self.home=profiles.base.parent.parent
        self.path=self.dir/'tray143.prefs'
        self.values=self.defaults.copy()
        try:
            values=json.loads(read(self.path))
        except FileNotFoundError:
            values={}
        if not isinstance(values,dict) or not all(k in self.defaults and type(v)==bool for k,v in values.items()):
            raise ValueError('preferences')
        self.values.update(values)
        # Keep TL13's closed schema readable on rollback.
        self.policy=self.dir/'reach217.prefs'
        try:
            d=json.loads(read(self.policy))
            if not isinstance(d,dict) or set(d)!={'external','switch'} or any(type(v)!=bool for v in d.values()):
                raise ValueError('policy')
        except FileNotFoundError:
            d=dict(external=True,switch=False)
        self.values.update(d)
        try:
            self.values['startup']=autostart(self.home)
        except (OSError,ValueError):
            self.values['startup']=None
        # No implicit permission from a file left by a failed transaction.
        for key in ('auto','external','switch'):
            if held(hold_path(self.dir,key)):
                self.values[key]=False
    def set(self,k,v):
        with self.lock:
            self._set(k,v)
    def _set(self,k,v):
        if type(v)!=bool:
            raise ValueError()
        if k in ('external','switch'):
            d={n:self.values[n] for n in ('external','switch')}
            d[k]=v
            write(self.policy,json.dumps(d))
            if read(self.policy)!=json.dumps(d):
                raise OSError('probe preference readback')
        elif k=='startup':
            autostart(self.home,v)
            if autostart(self.home)!=v:
                raise OSError('autostart readback')
        else:
            if k not in self.defaults:
                raise ValueError()
            d={n:self.values[n] for n in self.defaults}
            d[k]=v
            write(self.path,json.dumps(d))
            if read(self.path)!=json.dumps(d):
                raise OSError('preference readback')
        self.values[k]=v
    def profile(self,net,change=None):
        if change is not None:
            return profile_policy(self.dir,net,change)
        try:
            return profile_policy(self.dir,net)
        except (ValueError,OSError,TypeError):
            return False,0

class Instance:
    """lockf is released by the OS on crash. A coalesced empty marker
    only means 'show'. Producers retry the lock while waiting for ack."""
    def __init__(self,folder):
        self.folder=private(folder)
        self.request=self.folder/'activate'
        self.fd=safe_file(self.folder/'tray.lock',os.O_RDWR|os.O_CREAT,0o600,os.getuid())
    def start(self,show,wait=45):
        limit=time.monotonic()+wait
        sent=False
        while True:
            try:
                fcntl.lockf(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except (BlockingIOError,PermissionError):
                if not show:
                    return False
                if not sent:
                    try:
                        try:
                            fd=safe_file(self.request,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600,os.getuid())
                        except FileExistsError:
                            fd=safe_file(self.request,os.O_RDONLY,0o600,os.getuid())
                            try:
                                if os.read(fd,1):
                                    raise ValueError('invalid activation')
                            finally:
                                os.close(fd)
                        else:
                            os.close(fd)
                    except FileNotFoundError:
                        # The owner consumed the existing marker before open.
                        return False
                    except PermissionError as exc:
                        # It may also consume the marker between open and
                        # fstat. Keep all other safe_file checks fail-closed.
                        st=getattr(exc,'metadata',None)
                        if (st is None or st.st_nlink!=0 or st.st_uid!=os.getuid()
                                or not stat.S_ISREG(st.st_mode) or st.st_size
                                or stat.S_IMODE(st.st_mode)&~0o600):
                            raise
                        return False
                    sent=True
                if not self.request.exists():
                    return False
                if time.monotonic()>=limit:
                    raise TimeoutError('activation')
                time.sleep(.08)
            else:
                return True
    def requested(self):
        try:
            if read(self.request)!='':
                raise ValueError('invalid activation')
            self.request.unlink()
            return True
        except FileNotFoundError:
            return False
    def release(self):
        os.close(self.fd)
