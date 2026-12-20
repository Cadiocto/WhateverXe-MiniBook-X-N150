"""Latency and cancellation checks using the real dispatcher and helper against a synthetic OS.
Usage: python3 -IB observe76.py APP EXTRACTED-SYSTEMS-KIT . Does not use real radio or DHCP."""
import json,sys,time,tempfile,os
from pathlib import Path
from unittest.mock import patch
if os.getuid()==0 or not __debug__ or sys.platform!='linux':raise SystemExit(2)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'review/tl76'))
expected_app=Path(sys.argv[1]).resolve()
from scenarios import Host,field,dispatch,A,C,live,reopen,priv,axio
import telemetry,controller
assert Path(telemetry.__file__).resolve().parent==expected_app

def exported():
    with tempfile.TemporaryDirectory() as td:
        h=Path(td)
        boot=('b'*12,1000000000)
        logger=telemetry.Journal(h/'.local/share/ax101-217',boot=boot)
        for i,(current,persistent) in enumerate([(None,None),('U----','U--'),('-----','---'),('U----',None)]):
            state=dict(config='dhcp',object_kind='dhcp',object_state='inaccessible',
                    object_current=current,object_persistent=persistent,
                    port_valid=True,tentative=True,lease='PRE_BOUND',dhcp_sent=4,dhcp_recv=0,
                    route=False,agent_id='NEVER_SHOW',net=['NEVER_SHOW','02:00:00:00:00:01','wpa'])
            assert logger('handover',state=state,phase='boot_bind',rc=17,
                        dad_pending=True,wpa_ms=17000+i,ticket_left_ms=13000-i)
        assert logger('handover',phase='route_settle')
        with patch.object(telemetry,'boot_id',return_value=boot):
            text=telemetry.report(h,system=h/'empty',run=lambda *_:(127,'')).read_text()
        assert all(t not in text for t in ('NEVER_SHOW','02:00:00:00:00:01','U----','U--','object_current','object_persistent'))
        rows=[json.loads(line) for line in text.splitlines() if line.startswith('{')]
        assert any(row.get('phase')=='route_settle' for row in rows)
        seen={r['wpa_ms']:r for r in rows if 'wpa_ms' in r}
        assert sorted(seen)==list(range(17000,17004)),seen
        for i,(cur,pers) in enumerate(((None,None),(True,True),(False,False),(True,None))):
            r=seen[17000+i]
            assert r['ticket_left_ms']==13000-i and r['port_valid'] and r['dad_pending'] and r['tentative']
            assert r['dhcp_recv']==0 and r['dhcp_sent']==4 and not r['route']
            assert r['addr_six']==(cur is not None and pers is not None) and r['phase']=='boot_bind'
            for key,expected in [('current',cur),('persistent',pers)]:
                assert r[key+'_present']==(expected is not None)
                assert r.get(key+'_up_only') is expected
        print('EXPORTED76=PASS four records, unknown vs mismatch, route event and no raw identifiers')
def trial(source,delay,interrupt='',at=0,step=1.0,latency=False,inflight=False):
    with field(A,'INIT_REBOOT') as b:
        b.c.close()
        b.c.thread.start()
        reopen(b,live=False)
        host=Host(b,source)
        host.phase='PRE_BOUND'
        original,prop=host.run,host.prop
        t0=None
        fired=[]
        def setprop(k,v):
            nonlocal t0
            if t0 is None:t0=b.t
            code=prop(k,v)
            host.deadline=b.t+delay
            if inflight:
                # The reply counter may advance before DAD concludes.
                # No active IP or ACK fields are available yet.
                host.counter=[5,1,0]
            return code
        def do(args,*a,**kw):
            if latency and args[:2]==[axio.IP,'show-addr']:
                # Inject real command latency and account for it deterministically
                # on the isolated monotonic test clock.
                time.sleep(.002)
                b.tick(.002)
            now=0 if t0 is None else b.t-t0
            if t0 is not None and interrupt and not fired and (now>=at if at>=0 else 'drop' in host.ops):
                fired.append(round(now,3))
                if interrupt=='close':b.c.close()
                if interrupt=='user':b.c.submit('join',C)
                if interrupt=='revoke':b.c.settings.profile(A,(False,0))
                if interrupt=='pause':b.p.manual(True)
                if interrupt=='identity':host.scope='replacement'
                if interrupt=='boot':b.c.boot='b'*12
            rc,line=original(args,*a,**kw)
            if args[0]=='/usr/bin/netstat' and host.xid==101 and host.phase=='BOUND' and fired:
                if interrupt=='gateway':return rc,line.replace('198.51.100.1','198.51.100.77')
                if interrupt=='second':return rc,line+'default 198.51.100.33 UG 1 4 iwx0\n'
            return rc,line
        host.prop=setprop
        host.run=do
        pause=b.c.pause
        def clock_sleep(sec):
            if t0 is not None and sec>=.24:sec*=step
            return pause(sec)
        b.c.pause=clock_sleep
        with host.wire():
            b.tick(55)
            try:dispatch(b,'poll')
            except controller.Cancelled:
                assert interrupt in ('close','user')
            last=b.events[-1][0] if b.events else 'none'
            steps=list(host.ops)
            elapsed=round(b.t-t0,3) if t0 is not None else -1
            r=dict(kind=source,at=at,interrupt=interrupt,delay=delay,fired=fired,elapsed=elapsed,
                    step=step,latency=latency,inflight=inflight,ops=steps,last=last)
            print(json.dumps(r,sort_keys=True),flush=True)
            assert t0 is not None and steps.count('wpa')==1 and steps.count('drop')<=1 and steps.count('start')<=1,r
            if interrupt:
                assert fired and last!='ready' and 'start' not in steps,r
                assert steps.count('drop')==int(at<0),r
            elif delay>30:
                assert last!='ready' and elapsed<=30.3 and 'drop' not in steps and 'start' not in steps,r
            else:
                assert live(b,A) and last=='ready',r
                assert steps==(['wpa','ack'] if source=='new' else ['wpa','cached','drop','cache','start','ack']),r
            return r
if __name__=='__main__':
    if axio.V=='1.4.20 RUN217-RC5-TL74':
        for delay in (16.3,25.):
            try:trial('new',delay,inflight=True)
            except AssertionError as e:
                r=e.args[0]
                assert r['last']=='client_busy' and r['elapsed']==16 and r['ops']==['wpa']
            else:raise AssertionError('missing negative control')
        print('PREVIOUS_DAD=REPRODUCED 2')
        raise SystemExit(0)
    assert axio.V=='1.4.21 RUN217-RC5-TL76'
    exported()
    count=0
    for how in ('new','old'):
        for delay in (15.95,16.05,23.95,24.05,27.7,30.05,10000):
            for step in (.81,1.08):
                trial(how,delay,step=step,latency=delay==16.05)
                count+=1
    for delay in (28.8,29.3,29.45):trial('new',delay);count+=1
    for reason in ('close','user','revoke','pause','identity','boot'):
        for at in (15.75,16.25,23.75,24.25):
            trial('old',26.,reason,at);count+=1
    for reason in ('gateway','second'):
        trial('old',.7,reason,4.3);count+=1
    for reason in ('close','user','revoke','pause'):
        trial('old',.7,reason,-1);count+=1
    for delay in (15.,16.3,25.,29.,30.05,10000.):
        trial('new',delay,inflight=True);count+=1
    for reason in ('close','user','revoke','pause','identity','boot'):
        trial('new',26.,reason,19.,inflight=True);count+=1
    print('BOUNDARY76=PASS',count)
