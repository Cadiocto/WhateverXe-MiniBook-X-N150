"""AX101 independent model. Actual application decisions and command parsers.
Only a fake interface, monotonic clock, APs and DHCP peer. No real network calls."""
import contextlib,sys,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
APP=Path(sys.argv.pop(1)).resolve()
sys.path[:0]=[str(APP),str(ROOT/'reference/tests')]
import axio,controller,manager,storage,reach,priv,desktop,telemetry
from test_rc5 import A,B,C,D,Bench,empty,port,row
for mod in (axio,controller,manager,storage,reach,priv,desktop,telemetry):
    if Path(mod.__file__).resolve().parent!=APP:
        raise RuntimeError('wrong import '+mod.__name__)
def label(n):
    return 'ABCD'[[A,B,C,D].index(n)] if n in [A,B,C,D] else '-'
class Radio(Bench):
    # The control case clears the client on loss. All others preserve
    # a known client until an actual command changes it. Ports may change.
    def __init__(self,home):
        super().__init__(home)
        self.client='local'
        self.revision=1
        self.reads=0
        self.reply_after=None
    def reply(self):
        self.ack_at=None
        self.s=port(self.s['net'],self.s['epoch'])
        self.revision+=1
        self.steps.append('ACK')
    def now(self,*a):
        if self.ack_at is not None and self.t>=self.ack_at:
            self.reply()
        s=self.s.copy()
        n=s['net']
        # Synthetic C-locale outputs. Decode them with the version under test.
        wifi=('iwx0:connected:'+n[0]+':'+n[1].replace(':','\\:')+':'+n[2]+':good:54'
              if n else 'iwx0:disconnected:::::')
        address=s['address']+'/24' if s['ip'] else '0.0.0.0/0'
        addr='iwx0/v4:dhcp:'+('ok' if s['ip'] else 'down')+':'+address
        active=s['rcs']['dhcp']==0
        dhcp=('iwx0 '+s['lease']+' '+str(s['dhcp_sent'])+' '+str(s['dhcp_recv'])+' 0'+
              (' [BUSY]' if s.get('client_busy') else '')+'\n(Began, Expires, Renew) = L'+str(self.revision)
              if active else '')
        routes=('default '+s['gateway']+' UG 1 4 iwx0' if s['gateway'] else '')
        obs=axio.decode(wifi,addr,dhcp,routes,'enabled' if s.get('managed') else 'disabled',
                         '1-1-36-5180' if n==B else '1-1-6-2437' if n else '1-0-0-0')
        assert obs['present'] and obs['net']==n and obs['ip']==s['ip']
        s.update(obs)
        if hasattr(priv,'running_flag') and n:
            flags='iwx0: flags=1000843<UP,RUNNING,'+('DHCP,' if active else '')+'IPv4> mtu 1500'
            s['client_attached']=priv.running_flag(lambda *args:(0,flags))
            assert s['client_attached']==active
        if active:s['agent_id']=self.client
        if n and s['ip'] and s['lease'] in axio.LEASE:
            opt=dict(Xid=str(100+self.revision),Yiaddr=s['address'],
                     Router=s['address'].rsplit('.',1)[0]+'.1',ClasslessRoute='',DNSserv='192.0.2.9')
            s.update(priv.ack_fields(s,lambda cmd,timeout:(0,opt[cmd[-1]]),['192.0.2.9']))
        self.reads+=1
        return s
    def run_os(self,cmd,sec):
        if cmd==[priv.IP,'refresh-addr','iwx0/v4']:
            self.steps.append('renew')
            self.reply()
            return 0,''
        result=super().run_os(cmd,sec)
        if cmd==priv.IFC+['drop','wait','4']:
            self.s['tentative']=False
        if cmd==priv.IFC+['start','wait','0']:
            self.s.update(dhcp_sent=1,dhcp_recv=0,dhcp_bad=0)
        return result
    def call(self,n,**kw):
        if n=='scan':
            r=super().call(n,**kw)
            r.update(source='umac' if self.s.get('net') else 'foreground',age_ms=0)
            return r
        self.actions.append((self.t,n,kw.get('net')))
        def prop(key,value):
            assert n in ('wpa','open','radio_off','radio_on','leave')
            self.steps.append(n)
            if n in ('wpa','open'):
                old=self.s
                self.s=empty(port(kw['net'],old['epoch']+1))
                if old['rcs']['dhcp']==0:
                    # Only L2 changed. Copy observed L3 client and counters,
                    # remove default route as pif_status(down) would do.
                    self.s.update({k:old[k] for k in ('ip','address','lease','lease_id',
                                'rcs','dhcp_sent','dhcp_recv','tentative','config')})
                    if old['lease'] in ('BOUND','RENEWING','REBINDING'):
                        self.s.update(lease='INIT_REBOOT',dhcp_sent=1,dhcp_recv=0)
                    if self.reply_after is not None:
                        self.ack_at=self.t+self.reply_after
            else:
                self.s=port(None,self.s['epoch'])
                self.s['survey'].update(disabled=n=='radio_off',device_running=False)
            return 0
        with patch.object(priv,'snapshot',self.now),patch.object(priv,'discard_cache',lambda:self.steps.append('cache')):
            return priv.perform(n,kw,self.run_os,prop)
    def lose(self,retain,target=B,poll=True):
        # The AP vanishes after our own START, with no user OFF or leave.
        prev=self.s.copy()
        self.s=port(None,prev['epoch'])
        if retain:
            for k in ('ip','address','lease','lease_id','rcs','dhcp_sent','dhcp_recv','config'):
                self.s[k]=prev[k]
        else:
            self.ack_at=None
        self.aps[:]=[row(D,'excellent'),row(target,'good')]
        self.tick(2)
        if poll:self.run()
    def settle(self,seconds):
        until=self.t+seconds
        while self.t<until:
            self.tick(min(2,until-self.t))
            self.run()
    def break_route(self,wrong=False):
        gw=self.s['address'].rsplit('.',1)[0]+'.2' if wrong else ''
        self.s.update(gateway=gw,gateways=[gw] if gw else [],route=bool(gw))
    def choose(self,net):
        self.aps[:]=[row(A),row(B),row(C),row(D,'excellent')]
        self.tick(3)
        self.run('scan')
        assert self.c.fresh(net)
        self.run('join',net)
    def sample(self):
        return self.c.sample(self.c.seq)
@contextlib.contextmanager
def scene(auto=True,external=False,worker=False):
    if worker and external: raise AssertionError('no external calls')
    gate=contextlib.nullcontext() if worker else patch('reach.threading.Thread.start')
    with tempfile.TemporaryDirectory() as h,gate:
        b=Radio(h)
        b.c.boot='d'*12
        b.c.record(0,b.now(),True,True)
        for k,v in (('auto',auto),('refresh',True),('external',external),('switch',False)):
            b.c.settings.set(k,v)
        b.c.visible=True
        try:
            yield b
        finally:
            b.c.close()
            if b.c.thread.is_alive():
                b.c.thread.join(4)
                if b.c.thread.is_alive():raise RuntimeError('worker did not exit')

def dispatch(b,kind,*args):
    m=b.c
    if not m.submit(kind,*args):
        raise AssertionError('refused submit '+kind)
    if not m.thread.is_alive():m.thread.start()
    with m.cv:
        if not m.cv.wait_for(lambda:m.active is None and m.pending is None,timeout=5):
            raise RuntimeError('worker timed out')
    if any(k=='failure' and v.get('exc') for k,v in b.logs):
        raise RuntimeError('worker exception')

