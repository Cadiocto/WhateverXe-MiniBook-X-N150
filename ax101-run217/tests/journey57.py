"""Cross-layer return and fault isolation. No physical Wi-Fi or public traffic."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from tl57_paths import scene,go,lost,dispatch,patch,manager,reach,priv,telemetry,row,label,A,B,C,D
import threading,contextlib,time,json,errno,itertools
def request(b,s,fault):
    counts=iter((0,1))
    def counter():
        i=next(counts)
        return {'ipackets':('iwx',100+i*(0 if fault=='rx' else 6)),
                'opackets':('iwx',100+i*9),'ierrors':('iwx',i if fault=='rx' else 0)}
    def lookup(host):
        if fault=='nss':return None
        if fault=='late_dns':raise TimeoutError()
        return '8.8.8.8'
    def transport(s,h,ip):
        if fault in ('wan','rx','arp'):raise OSError(errno.ENETUNREACH,'stand')
        if h in reach.HOSTS:
            if fault=='both':return 'unknown'
            return 'internet' if h==reach.HOSTS[0] else 'unknown'
        if fault=='tls':raise reach.ssl.SSLCertVerificationError('local fixture')
        if fault=='web':return 'unreachable'
        if fault=='redirect':return 'partial'
        return 'internet'
    def arp(cmd,timeout):
        assert cmd==['/usr/sbin/arp','-an']
        flags='U' if fault=='arp' else 'D 00:11:22:33:44:55'
        return 0,'iwx0 '+s['gateway']+' 255.255.255.255 '+flags
    with patch.object(reach.sys,'platform','sunos5'),patch.object(reach,'servers',return_value=['192.0.2.9']), \
         patch.object(reach,'system',lookup),patch.object(reach,'packets',counter),patch.object(reach,'command',arp), \
         patch.object(reach,'resolve',return_value=None if fault=='dns' else '8.8.8.8'), \
         patch.object(reach,'route',return_value='other_route' if fault=='vpn' else 'iwx'),patch.object(reach,'secure',transport):
        return reach.check(s)

def wait_until(fn):
    stop=time.monotonic()+3
    while not fn():
        assert time.monotonic()<stop,'watch timeout'
        time.sleep(.005)

def scheduler(dst,allowed,late,outcome):
    with scene(worker=True) as b:
        m=b.c
        m.visible=False
        m.settings.set('external',allowed)
        pending=threading.Event()
        release=threading.Event()
        calls=[]
        def check(s):
            calls.append((label(s['net']),s['epoch']))
            if s['net']==C and late:
                pending.set()
                if not release.wait(5):raise RuntimeError('wait')
                return dict(probe='internet',web_ok=2)
            return request(b,s,outcome if s['net']==dst else 'ok')
        m.watch.probe=check
        dispatch(b,'join',C)
        if allowed:
            if late:assert pending.wait(2)
            else:
                wait_until(lambda:not m.watch.out.empty())
                dispatch(b,'poll')
                assert m.watch.status=='internet'
        lost(b,dst)
        dispatch(b,'poll')
        assert b.s['net']==dst and manager.ready(b.sample())
        assert not m.visible and m.watch.status!='internet'
        release.set()
        if allowed:
            if late:
                wait_until(lambda:not m.watch.out.empty())
                dispatch(b,'poll')
                assert m.watch.status!='internet'
            wait_until(lambda:not m.watch.out.empty())
            dispatch(b,'poll')
            assert m.watch.status==('internet' if outcome=='ok' else 'partial'),m.watch.details
            assert calls==[('C',2),(label(dst),3)],calls
            last=b.events[-1]
            assert last[2]['internet']==m.watch.status
        else:
            for i in range(5):b.tick();dispatch(b,'poll')
            assert not calls and not m.watch.busy and not m.watch.key
        assert not b.ops('open') and not b.ops('renew') and not b.ops('radio_off') and not m.prefs['switch']
        print('WATCH57',label(dst),allowed,late,outcome,m.seq,round(b.t,2),calls,m.watch.status,flush=True)

expected={'ok':'internet','both':'internet','nss':'dns_down','dns':'dns_down','wan':'unreachable','rx':'unreachable',
          'tls':'tls_error','web':'partial','vpn':'other_route','redirect':'partial','arp':'gateway_down','late_dns':'unknown'}
def compare(fault,mode):
    with scene(external=True) as b:
        b.c.visible=False
        go(b)
        lost(b,A)
        b.run()
        assert b.ops('wpa')==[C,A] and manager.ready(b.sample())
        begin=b.t
        i=len(b.steps)
        if fault=='route':b.break_route()
        before=request(b,b.sample(),fault)
        assert before['probe']==expected.get(fault,'offline'),(fault,before)
        if mode=='renew':b.run('renew')
        if mode=='power':
            b.run('power_off')
            b.run('power_on')
        # Holding the same fault past intervention prevents accidental attribution.
        b.settle(max(0,begin+14-b.t))
        local=b.sample()
        assert manager.ready(local) and local['net']==A,(fault,mode,b.steps)
        after=request(b,local,fault)
        assert after['probe']==expected.get(fault,'internet'),(fault,mode,after)
        if fault=='rx':assert after['delta_ipackets']==0 and after['delta_opackets']>0
        if mode=='wait':
            assert b.steps[i:]==(['renew','ACK'] if fault=='route' else []),(fault,b.steps[i:])
        if mode=='renew':assert b.steps[i:].count('renew')+b.steps[i:].count('start')==1
        if mode=='power':assert b.steps[i:].count('radio_off')==b.steps[i:].count('radio_on')==1
        assert not b.ops('open') and not b.c.prefs['switch']
        b.tick(2)
        assert request(b,b.sample(),'ok')['probe']=='internet'
        print('LAYER57',json.dumps(dict(fault=fault,mode=mode,mono=round(b.t,3),operation=b.c.seq,
            actions=b.steps[i:],before=before['probe'],after=after['probe'],after_restore='internet',
            stats={k:v for k,v in after.items() if k.startswith(('delta_','web_ok','service_ok','nss_ok'))})),flush=True)

def race(stage):
    with scene(worker=True) as b:
        dispatch(b,'join',C)
        lost(b,B)
        m=b.c
        hit=threading.Event()
        resume=threading.Event()
        previous=m.call
        def call(name,**kw):
            if name==stage and not hit.is_set():
                hit.set()
                assert resume.wait(3)
            return previous(name,**kw)
        m.call=call
        assert m.submit('poll') and hit.wait(3)
        assert not m.submit('scan') and not m.submit('check') and not m.submit('renew')
        assert m.submit('power_off')
        resume.set()
        with m.cv:assert m.cv.wait_for(lambda:m.active is None and m.pending is None,5)
        assert not m.prefs['enabled'] and not b.ops('open')
        assert b.steps[-1]=='radio_off' and b.steps.count('start')<=2
        assert not any(k=='failure' and v.get('exc') for k,v in b.logs)
        print('CONCURRENT57',stage,m.seq,round(b.t,3),b.steps)

if __name__=='__main__':
    assert __debug__
    for dst in (A,B):
        scheduler(dst,False,False,'ok')
        for delayed,fault in itertools.product((False,True),('ok','web')):
            scheduler(dst,True,delayed,fault)
    for stage in ('drain','wpa','fresh'):race(stage)
    for f in (*expected,'route'):
        for mode in ('wait','renew','power'):compare(f,mode)
    print('JOURNEY57=PASS 10 scheduler 3 concurrent 39 intervention controls')
