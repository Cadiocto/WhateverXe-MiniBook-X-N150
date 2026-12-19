"""Model the device, OS commands and peer. Exercise the real dispatcher,
cold gate, privileged policies, receipt store and Watch. TLS I/O is local only."""
import contextlib,itertools,json,os,statistics,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from paths62 import A,B,C,D,M,scene,dispatch,row,test_rc5,live,storage,manager,priv,reopen
from tl57_paths import axio,telemetry,controller,port
from journey60 import settle,check,request,survey,label
from traffic62 import endpoint
import desktop
def stamp(b,event):
    b.times.setdefault(event,round(b.t,3))

def enabled(b):
    def probe(s):
        stamp(b,'probe')
        r=request(b,s,b.fault)
        if r.get('nss_ok'):stamp(b,'nss')
        if r.get('web_ok'):stamp(b,'https')
        return r
    b.c.watch.probe=probe
    b.c.settings.set('external',True)

@contextlib.contextmanager
def cold(dst=A,phase='INIT_REBOOT',state='inaccessible',addr='0.0.0.0/0',
         auto=True,delay=.5,cache=False,retain=False):
    with scene(worker=True,auto=auto) as b:
        b.c.close()
        if not retain:b.c.guard_path.unlink()
        b.s=port(None,0)
        b.s.update(running=True,dhcp_sent=2,dhcp_recv=0)
        b.boot_phase=phase
        b.aps[:]=[row(D,'excellent'),dict(row(dst,'good',5 if dst==B else 2),psk=True)]
        b.reply_after=delay
        b.delay=.3
        b.t=16.
        b.times={'os':0.,'tray':16.}
        b.fault='ok'
        b.service=True
        b.change=None
        b.carrier=False
        b.cached=cache
        original=b.now
        reply=b.reply
        def ack():
            reply()
            if b.s['epoch']==1 and 'start' not in b.steps:
                b.s.update(dhcp_sent=3)
                if b.cached:
                    b.s.update(dhcp_recv=0)
                    b.steps[-1]='CACHE_BOUND'
        b.reply=ack
        def now(*a):
            if b.s['epoch']:
                r=original(*a)
                if r['survey'].get('disabled'):r['running']=False
                if r.get('port_valid'):stamp(b,'port')
                if r.get('ack_match') and r['dhcp_recv']>0:
                    stamp(b,'ack')
                    if r['route']:stamp(b,'route')
                return r
            if not b.service:return dict(present=False,abi=False,net=None)
            stamp(b,'interface')
            d=b.boot_phase
            b.s.update(lease=d or 'UNKNOWN',rcs={'dhcp':0 if d else 2})
            adr='iwx0/v4:dhcp:'+state+':'+addr
            obs=axio.decode('iwx0:disconnected:::::',adr,'iwx0 '+d+' 2 0 0' if d else '',
                            '','disabled','1-0-0-0')
            flags=('UP,' if state=='inaccessible' else '')+('DHCP,' if d else '')
            flags+=('RUNNING,' if b.carrier else '')+'IPv4'
            obs.update(priv.interface_flags(lambda *a:(0,'iwx0: flags=801<'+flags+'> mtu 1500')))
            if d:obs.update(agent_id=b.client)
            if b.s['survey'].get('disabled'):obs.update(running=False)
            return dict(b.s,**obs)
        b.now=now
        m=b.new()
        m.boot='d'*12
        if retain:m.boot='c'*12
        m.visible=False
        prev=m.call
        b.calls=[]
        def trace(n,**kw):
            if n=='scan':
                stamp(b,'scan')
                if not b.s['epoch']:b.tick(.12)
            if n in ('wpa','open'):
                stamp(b,'choice')
                if b.change:
                    f,b.change=b.change,None
                    f()
                b.tick(.25)
            r=prev(n,**kw)
            if n=='scan':stamp(b,'found')
            if n in ('wpa','open') and not r['rc']:stamp(b,'wpa')
            if n!='status':b.calls.append((n,r.get('stage','-'),r['rc']))
            return r
        m.call=trace
        yield b

def ready(b,dst):
    assert live(b,dst),(b.events[-1][0],b.calls,b.steps,b.logs[-1][0])
    assert not b.c.prefs['switch'] and b.c.pending_lease['confirmed']
    assert b.c.pending_lease['client']['origin']
    assert not b.ops('open') and not b.ops('renew')

def boot(b,dst=A,manual=False):
    if manual:
        dispatch(b,'scan')
        dispatch(b,'join',dst)
    else:dispatch(b,'poll')
    ready(b,dst)

def launch(b,dst,case,fetch):
    manual=case=='manual'
    if case=='later':
        b.change=lambda:setattr(b,'boot_phase','SELECTING')
    if case=='carrier':
        b.change=lambda:setattr(b,'carrier',True)
    if case=='delayed':
        b.service=False
        dispatch(b,'poll')
        assert not b.steps
        b.tick(2)
        b.service=True
    stamp(b,'service')
    if case in ('later','carrier'):
        dispatch(b,'poll')
        assert not b.steps,(case,b.steps)
        b.tick(3)
    boot(b,dst,manual)
    if case=='cached':
        assert b.steps==['wpa','CACHE_BOUND','drop','cache','start','ACK']
    elif case=='silent':
        assert b.steps==['wpa','drop','cache','start','ACK']
    elif case=='vacant':
        assert b.steps==['wpa','cache','start','ACK']
    else:
        assert b.steps==['wpa','ACK'],(case,b.steps)
    assert 'ACK' in b.steps and not b.ops('radio_off') and not b.ops('radio_on')
    enabled(b)
    settle(b)
    details=check(b,dst,b.sample(),'ok')
    stamp(b,'display')
    t=b.times
    assert t['tray']<=t['service']<=t['interface']<=t['scan']<=t['found']<=t['choice']<=t['wpa']
    assert t['wpa']<=t['port']<=t['ack']<=t['route']<=t['probe']<=t['nss']<=t['https']<=t['display']
    assert len(b.ops('wpa'))==(2 if case in ('later','carrier') else 1)
    evidence=fetch()
    print('BOOT64',json.dumps(dict(net=label(dst),case=case,steps=b.steps,calls=b.calls,
          t_os=t,t_tray={k:round(v-t['tray'],3) for k,v in t.items()},
          path=details,io=evidence,cancel=sum(rc!=0 for _,_,rc in b.calls))),flush=True)
    return t['display']-t['tray']

def matrix():
    count=0
    with endpoint() as fetch:
        for dst,case in itertools.product((A,B,C),('cold','manual','empty','cache_prefix','select','later','carrier',
                                  'delayed','vacant','late_ack','early_ack','silent','cached','old_boot')):
            delay={'silent':None,'late_ack':8.7,'early_ack':0.}.get(case,.5)
            addr={'empty':'','cache_prefix':'192.0.2.17/24','select':'0.0.0.0','cold':'?'}.get(case,'0.0.0.0/0')
            phase='SELECTING' if case=='select' else '' if case in ('later','vacant') else 'INIT_REBOOT'
            times=[]
            for _ in range(3):
                with cold(dst,phase,'down' if case in ('select','later') else 'inaccessible',
                          addr,case!='manual',delay,case=='cached',case=='old_boot') as b:
                    try:
                        times.append(launch(b,dst,case,fetch))
                    except BaseException:
                        print('FAIL64',label(dst),case,b.calls,b.steps,b.times,flush=True)
                        raise
                    count+=1
            print('STATS64',label(dst),case,len(times),'median',round(statistics.median(times),3),
                  'max',round(max(times),3),'failures',0,flush=True)
    print('BOOT64_PASS',count,flush=True)

class Startup(unittest.TestCase):
    def test_denials(self):
        for fault in ('agent','lease','other_default','carrier','busy','flags','recv','bad','static','managed',
                      'client','epoch','present','route','ip','dup','duplicate','second','malformed','unknown','missing_flag'):
            with self.subTest(fault=fault),cold() as b:
                a=b.now()
                changes=dict(agent={'agent_id':'different'},lease={'lease':'BOUND'},busy={'client_busy':True},
                             flags={'client_unsafe':True},recv={'dhcp_recv':1},bad={'dhcp_bad':1},
                             static={'config':'static'},client={'client_attached':False},epoch={'epoch':1},
                             present={'present':False},missing_flag={'client_attached':None})
                s=dict(a,**changes.get(fault,{fault:True}))
                if fault in ('dup','duplicate','second','malformed','unknown'):
                    x={'second':'inaccessible:?\niwx0/second:static:down:','malformed':'down',
                       'unknown':'inaccessible:bad'}.get(fault,fault+':?')
                    s.update(axio.decode('iwx0:disconnected:::::','iwx0/v4:dhcp:'+x,
                             'iwx0 INIT_REBOOT 2 0 0','','disabled','1-0-0-0'))
                    assert s['config']=='conflict'
                data=dict(net=A,auto=True,pmk='1'*64,boot_key=axio.boot_key(a),boot_sent=2)
                for seq in ([s],[a,s]):
                    with patch.object(priv,'snapshot',side_effect=seq):
                        nope=lambda *_:self.fail('side effect '+fault)
                        r=priv.perform('wpa',data,nope,nope)
                        self.assertTrue(r['rc'])
    def test_no_claim(self):
        for fault in ('agent','ticket','prior','busy','reset','carrier','boot','foreign','flag','route','silent'):
            with self.subTest(fault=fault),cold(delay=None) as b:
                call=b.c.call
                now=b.now
                def boundary(n,**kw):
                    r=call(n,**kw)
                    if n=='wpa':
                        if fault=='agent':b.client='other'
                        if fault=='ticket':r['boot_ticket']='0'*64
                        if fault=='prior':r['boot_time']=0
                        if fault=='busy':b.s.update(client_busy=True)
                        if fault=='reset':b.s.update(dhcp_sent=1)
                        if fault=='carrier':b.now=lambda *a:dict(now(*a),carrier=False)
                        if fault=='boot':b.c.boot='000000000000'
                        if fault=='foreign':b.s.update(epoch=2)
                        if fault=='flag':b.now=lambda *a:dict(now(*a),client_unsafe=True)
                        if fault=='route':b.now=lambda *a:dict(now(*a),other_default=True)
                        if fault=='silent':b.p.save(A,'3'*64)
                    return r
                b.c.call=boundary
                dispatch(b,'poll')
                for i in range(4):
                    b.tick(10)
                    dispatch(b,'poll')
                self.assertEqual(b.steps,['wpa'])
                self.assertFalse(live(b,A))
    def test_relogin(self):
        with cold() as b:
            boot(b)
            for i in range(2):
                reopen(b)
                ready(b,A)
                self.assertEqual(b.steps,['wpa','ACK'])
    def test_diagnostics(self):
        for addr,form in (('','empty'),('?','unspecified'),('0.0.0.0/0','zero_prefix'),
                          ('192.0.2.7','address'),('192.0.2.7/24','address_prefix')):
            with cold(addr=addr) as b:
                b.client='sentinel-agent-64'
                s=b.now()
                d=telemetry.clean(dict(event='sample',**telemetry.flatten(s)))
                for delta,reason in (({},'no_carrier'),({'managed':True},'managed'),
                                     ({'config':'conflict'},'address_conflict'),
                                     ({'managed':True,'rcs':{'nwam':2}},'manager_unknown'),
                                     ({'object_state':'down'},'waiting_link')):
                    why=telemetry.path_state(dict(s,**delta),None)
                    assert why['local']==reason and why['external']=='not_measured',why
                assert d['radio_gate']=='boot_wait' and d['object_state']=='inaccessible'
                assert d['addr_form']==form and d['object_kind']=='dhcp'
                assert d['client_attached'] and d['interface_up'] and not d['carrier']
                for x in ('192.0.',b.client,A[0],A[1],s['object_id'],'1'*64):self.assertNotIn(x,json.dumps(d))

if __name__=='__main__':
    assert __debug__ and sys.platform=='linux' and os.geteuid()
    if 'tests' in sys.argv:unittest.main(argv=[sys.argv[0]],verbosity=2)
    else:matrix()
