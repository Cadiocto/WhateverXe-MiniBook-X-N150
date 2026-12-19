"""Non-root Linux replay for AX101. The application parser, manager queue and
privileged policy are real. Radio, IP state, clocks and tool results are models.
The WPA boundary returns a deliberate refusal. This test measures reachability
of that boundary only. It never authenticates, starts DHCP or uses a real NIC.
"""
import json, os, sys, tempfile
from pathlib import Path
from unittest.mock import patch

if os.geteuid()==0 or sys.platform!='linux' or not __debug__:
    raise SystemExit('Use python3 -IB as a non-root user on an offline Linux test host')
APP=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(APP))
import axio, manager, storage, priv, desktop
for module in (axio,manager,storage,priv,desktop):
    assert Path(module.__file__).resolve().parent==APP
A=['SavedLab','02:00:00:00:01:01','wpa']
D=['OpenLab','02:00:00:00:01:02','none']
def scanline(n):
    return ':'.join(['iwx0',n[0],n[1].replace(':','\\:'),n[2],
                    'excellent' if n==D else 'good','54','g'])

class Boot:
    def __init__(self,home,addr,lease,managed=False,auto=True):
        self.home=Path(home)
        self.addr=addr
        self.lease=lease
        self.managed=managed
        self.t=16.
        self.n=3
        self.events=[]
        self.logs=[]
        self.calls=[]
        self.writes=[]
        self.tools=[]
        self.p=storage.Profiles(self.home)
        self.p.save(A,'1'*64)
        self.m=manager.Manager(self.p, lambda g,k,s,e:self.events.append(k),
            lambda k,**kw:self.logs.append((k,kw.get('exc'))),self.call,lambda:self.t,self.tick)
        self.m.smf_due=1e10
        self.m.boot='a'*12
        self.m.settings.set('auto',auto)
        self.m.settings.set('external',False)
        self.m.settings.set('switch',False)
        self.m.settings.set('enabled',True)
        self.m.settings.set('refresh',True)
    def tick(self,n):
        self.t+=n
    def now(self,*args):
        d=('iwx0 '+self.lease+' '+str(self.n)+' 0 0') if self.lease else ''
        s=axio.decode('iwx0:disconnected:::::',self.addr,d,'',
                      'online' if self.managed else 'disabled','1-0-0-0')
        s.update(rcs=dict(addr=0,dhcp=0 if d else 2,nwam=0,wifi=0,routes=0,meta=0),
                 epoch=0,started_ns=0,port_valid=False,leaving=0,checking_radio=0,
                 parked=True,mlme=1,passes=1,published=0,fw_faults=0,fw_dead=0,fw_hold=0,
                 survey=dict(disabled=False,device_running=True),stops=0,ack_match=False,
                 ack_id='',client_attached=bool(d) if s['config']=='dhcp' else None)
        if d:s.update(agent_id='local')
        return s
    def run(self,cmd,sec):
        if cmd[:2]==[axio.DL,'scan-wifi']:
            self.tools.append('scan')
            return 0,'\n'.join(scanline(n) for n in (D,A))+'\n'
        if cmd==['/usr/sbin/ifconfig','iwx0','inet']:
            return 0,'iwx0: flags=1000801<UP,'+('DHCP,' if self.lease else '')+'IPv4> mtu 1500'
        if cmd[:3]==['/usr/sbin/ifconfig','iwx0','dhcp'] and len(cmd)>3:
            self.tools.append('dhcp-'+cmd[3])
        else:
            self.tools.append('other:'+cmd[0].split('/')[-1])
        return 16,''
    def call(self,n,**kw):
        if n!='status':self.calls.append(n)
        def prop(key,val):
            self.writes.append(n if n!='wpa' or kw.get('net')==A else 'wrong-wpa')
            return 16  # stop at requested radio operation, no secrets logged
        with patch.object(priv,'snapshot',self.now):
            return priv.perform(n,kw,self.run,prop)
    def send(self,op,*args):
        m=self.m
        assert m.submit(op,*args),op
        if not m.thread.is_alive(): m.thread.start()
        with m.cv:
            assert m.cv.wait_for(lambda:m.active is None and m.pending is None,timeout=4)
        assert not any(k=='failure' and v for k,v in self.logs), self.logs[-4:]
        return self.events[-1] if self.events else '-'
    def close(self):
        self.m.close()
        if self.m.thread.is_alive():
            self.m.thread.join(4)
            assert not self.m.thread.is_alive()

def trial(addr,lease='INIT_REBOOT',managed=False,mode='auto'):
    with tempfile.TemporaryDirectory() as h:
        b=Boot(h,addr,lease,managed,auto=mode!='manual')
        try:
            s=b.now()
            result=dict(config=s['config'],lease=s['lease'],safe=bool(manager.safe(s)),mode=mode)
            if mode=='power':
                result['end']=b.send('power_off')
                result['saved_enabled']=desktop.Settings(b.p).values['enabled']
                for _ in range(9):
                    b.tick(2.17)
                    b.send('poll')
                result['power_failed']=b.events.count('power_failed')
            else:
                result['end']=b.send('poll' if mode=='auto' else 'refresh')
                if mode=='manual' and b.m.fresh(A):
                    result['end']=b.send('join',A)
            result.update(calls=b.calls,radio=b.writes,tools=b.tools)
            return result
        finally:
            b.close()

def matrix():
    print('Tray',axio.V)
    failed=[]
    total=0
    for name,addr,lease,owner in (
        ('NO_CLIENT','iwx0/v4:dhcp:down:0.0.0.0/0','',False),
        ('WAIT_LINK','iwx0/v4:dhcp:inaccessible:0.0.0.0/0','INIT_REBOOT',False),
        ('WAIT_LEASE','iwx0/v4:dhcp:down:0.0.0.0/0','INIT_REBOOT',False),
        ('SELECT','iwx0/v4:dhcp:down:0.0.0.0/0','SELECTING',False),
        ('LINK_EMPTY','iwx0/v4:dhcp:inaccessible:','INIT_REBOOT',False),
        ('LINK_SELECT','iwx0/v4:dhcp:inaccessible:0.0.0.0/0','SELECTING',False),
        ('STATIC','iwx0/v4:static:ok:192.0.2.7/24','',False),
        ('DUP','iwx0/v4:dhcp:duplicate:192.0.2.7/24','INIT_REBOOT',False),
        ('SECOND','iwx0/v4:dhcp:down:0.0.0.0/0\niwx0/other:static:ok:192.0.2.7/24','INIT_REBOOT',False),
        ('NWAM','iwx0/v4:dhcp:inaccessible:0.0.0.0/0','INIT_REBOOT',True)):
        for mode in ('auto','manual','power'):
            res=trial(addr,lease,owner,mode)
            # Cases with a pending client model an idle, authorized system
            # configuration on first boot. Do not commandeer the client.
            # A radio-only admission is sufficient at this boundary.
            positive=name in ('WAIT_LINK','WAIT_LEASE','NO_CLIENT','SELECT','LINK_EMPTY','LINK_SELECT')
            if mode=='power':
                # Diagnostic path: OFF request was not acknowledged by our
                # mock. Do not score this as a radio OFF success.
                res['result']='OBS'
            else:
                total+=1
                if positive:
                    ok=(res['tools'].count('scan')>0 and res['radio']==['wpa']
                        and not any(v!='scan' for v in res['tools']))
                else:
                    ok=not res['radio'] and all(v=='scan' for v in res['tools'])
                if not ok: failed.append(name+'/'+mode)
                res['result']='PASS' if ok else 'FAIL'
            print(name,json.dumps(res,sort_keys=True),flush=True)
    print(json.dumps(dict(assertions=total,failed=failed),sort_keys=True))
    return int(bool(failed))

if __name__=='__main__':
    sys.exit(matrix())
