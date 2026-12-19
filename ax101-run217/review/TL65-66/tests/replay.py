"""AX101 TL64 independent functional checks. Linux, unprivileged, synthetic.
python3 -IB tests/replay.py [APP_DIR]  (default: frozen TL64 app from source)
No live network or system commands. Uses actual Manager, worker and helper logic.
"""
import json, os, sys
from pathlib import Path
assert __debug__ and sys.platform == 'linux' and os.geteuid()
BASE=Path(__file__).resolve().parents[1] / 'reference'
APP=Path(sys.argv[1] if len(sys.argv)>1 else BASE/'source').resolve()
sys.argv[1:]=[str(APP)]
sys.path.insert(0,str(BASE/'ax101-run217/tests'))
from boot64 import (cold,dispatch,live,axio,manager,A,B,C,D,label,priv,row,
                    enabled,settle,check,storage,controller)
for mod in (axio,manager,storage,controller,priv):
    assert Path(mod.__file__).resolve().parent==APP,mod
# A and B home-like, C mobile-like, D a strong open AP without consent.
# First two rows and the short waits are liveness controls. No claim may
# become valid before the matching new ACK in any of these cases.
cases={
    'direct':{},'select':{'select':True},
    'nak_early':{'nak':0.0},'nak_late':{'nak':1.0},
    'carrier_1.25':{'carrier':1.25},'carrier_1.5':{'carrier':1.5},
    'carrier_4':{'carrier':4},'busy_1.25':{'busy':1.25},'busy_3':{'busy':3},
    'nak_agent_change':{'nak':1.0,'foreign':True},
    'carrier_agent_change':{'carrier':4,'foreign':True},
    'busy_agent_change':{'busy':3,'foreign':True},
    'nak_wrong_route':{'nak':1.0,'wrong':True},
}
def trial(net,name,manual,home=None):
    spec=cases[name]
    allowed=not (spec.get('foreign') or spec.get('wrong'))
    with cold(net,phase='INIT_REBOOT',state='inaccessible',addr='?',auto=not manual,delay=6.) as b:
        base=b.now
        at=None
        phases=[]
        badflag='nak' in spec
        early_ready=[]
        fresh_calls=[]
        invoke=b.c.call
        def call(n,**kw):
            if n=='fresh' and kw.get('boot_ticket'):
                offset=round(b.t-at,3) if at is not None else -1
                r=invoke(n,**kw)
                fresh_calls.append([offset,r['rc']])
                return r
            return invoke(n,**kw)
        b.c.call=call
        def sample(*args):
            nonlocal at
            v=base(*args)
            if v.get('epoch')!=1 or 'start' in b.steps:return v
            if at is None: at=b.t
            t=round(b.t-at,5)
            if v.get('rcs',{}).get('dhcp')!=0:return v
            # The input is what the agent's CLI could show. No attempt is
            # made to infer a packet's type from the BAD count alone.
            bad=int(badflag and t>=spec['nak'])
            if t>=6:
                phase,sent,received='BOUND',4,1+bad
            elif (badflag or spec.get('select')) and t>=4:
                phase,sent,received='REQUESTING',4,bad
            elif (badflag or spec.get('select')) and t>=2:
                phase,sent,received='SELECTING',3,bad
            else:
                phase,sent,received='INIT_REBOOT',2,bad
            status=f'iwx0 {phase} {sent} {received} {bad}'
            if t<spec.get('busy',0):status+=' [BUSY]'
            fields=axio.decode('iwx0:disconnected:::::','iwx0/v4:dhcp:inaccessible:?',status,'','disabled','1-0-0-0')
            for k in ('lease','dhcp_sent','dhcp_recv','dhcp_bad','client_busy','client_unsafe','primary'):v[k]=fields[k]
            if spec.get('foreign') and t>=1:v['agent_id']='second-model-process'
            if spec.get('wrong') and t>=6:
                v.update(ack_match=False,onlink=False)
            carrier=bool(v.get('net') and t>=spec.get('carrier',0))
            flags='UP,BROADCAST,DHCP,'+('RUNNING,' if carrier else '')+'MULTICAST,IPv4'
            v.update(priv.interface_flags(lambda *a:(0,'iwx0: flags=801<'+flags+'> mtu 1500')))
            if not v['ip']:
                v.update(object_state='ok' if carrier else 'inaccessible',addr_form='unspecified')
            record=(status,carrier)
            if not phases or phases[-1][1:]!=record:phases.append((t,*record))
            return v
        b.now=sample
        if manual:
            dispatch(b,'scan')
            dispatch(b,'join',net)
        else:dispatch(b,'poll')
        event=b.events[-1][0]
        assert at is not None and b.steps[0]=='wpa',b.steps
        for _ in range(35):
            b.tick(2)
            dispatch(b,'poll')
        s=b.sample()
        pre=list(b.steps)
        local=bool(s.get('net')==net and s.get('ack_id') and s.get('ack_address_match') and s.get('onlink') and
                   s.get('ip') and s.get('route') and s.get('ack_match') and s.get('port_valid') and s.get('lease')=='BOUND')
        ready=bool(live(b,net))
        claim=bool((b.c.pending_lease or {}).get('confirmed'))
        for key,state,extra in b.events:
            if key=='ready' and (not state.get('ip') or not state.get('ack_match') or not state.get('route') or state.get('lease')!='BOUND'):
                early_ready.append(key)
        web='not_reached'
        if ready and local and allowed:
            enabled(b);settle(b)
            web=check(b,net,b.sample(),'ok')['result']
            b.c.settings.set('external',False)
        elapsed=round(b.t-at,3)
        passed=(claim==ready==allowed and pre==['wpa','ACK'] and not early_ready
                and (not allowed or local and web=='internet'))
        result=dict(case=name,dst=label(net),manual=manual,phases=phases,model_seconds=elapsed,bind=fresh_calls,
                    outcome=event,steps=pre,matching_ACK_and_route=local,
                    counters=[s['dhcp_sent'],s['dhcp_recv'],s['dhcp_bad']],confirmed=claim,ready=ready,expected=allowed,model_web=web)
        if home is not None:
            # Positive controls and fault cases retain exactly the same client.
            # The radio drops C, no user action, no WAN-based switching.
            assert net==C and not manual and allowed and not b.c.prefs['switch']
            b.lose(True,home,poll=False)
            b.s.update(ip=False,address='',ack_match=False,gateway='',gateways=[],route=False,onlink=False)
            for _ in range(16):
                b.tick(2);dispatch(b,'poll')
                if live(b,home):break
            recovered=live(b,home)
            if recovered:
                enabled(b);settle(b)
                recovered=check(b,home,b.sample(),'ok')['result']=='internet'
            result.update(return_to=label(home),recovered=recovered,after=b.events[-1][0],after_steps=b.steps[len(pre):])
            # This score concerns only the return, not the first-stage verdict.
            passed=(recovered and b.steps.count('wpa')==2 and b.steps.count('drop')<=1
                    and b.steps.count('start')<=1 and not set(b.steps)&{'radio_off','radio_on','renew','open'})
        result['result']='PASS' if passed else 'FAIL'
        return result

def main():
    data=[trial(n,case,m) for n in (A,B,C) for m in (False,True) for case in cases]
    more=[trial(C,case,False,home) for home in (A,B) for case in ('direct','nak_early','nak_late','carrier_4','busy_3')]
    for r in data+more:print(json.dumps(r,sort_keys=True))
    for title,rows in [('COLD',data),('AP_LOSS',more),('TOTAL',data+more)]:
        print(title,len(rows),'PASS',sum(r['result']=='PASS' for r in rows),'FAIL',sum(r['result']=='FAIL' for r in rows))
    if any(r['result']!='PASS' for r in data+more):sys.exit(1)
if __name__=='__main__':main()
