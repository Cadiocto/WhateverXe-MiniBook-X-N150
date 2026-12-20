"""AX101 TL74. Only nonroot, isolated Linux. Commands, time, DHCP, WPA and driver are simulated.
python3 -IB scenarios.py /absolute/path/to/app /absolute/path/to/input
The accompanying score.py evaluates the output. It does not import candidate code."""
import sys,json
from pathlib import Path
src=Path(sys.argv.pop())
sys.path.insert(0,str(src/'tests'))
from commands import Host,field,dispatch,live,A,C,reopen,priv,axio
from journey60 import survey

# Each mode uses a new home, manager, monotonic clock and peer.
MATRIX=[('new',.7),('cached',.7),('new',14.2),('cached',14.2)]
MATRIX += [(kind,t) for t in (16.5,20,23,25) for kind in ('new','cached')]
MATRIX += [(f,.7) for f in ('no_route','route_appears','route_vanishes','one_empty','one_full',
                            'read_dhcp','read_route','read_addr')]
MATRIX += [('new',31),('cached',31),('cached',10000),('change_agent',22),('edit_profile',22),
           ('counter_reset',22),('duplicate',22),('route_agent',.7),('route_profile',.7),
           ('route_duplicate',.7),('route_fresh',.7)]

def case(mode,fault,wait):
    with field(A,'INIT_REBOOT') as b:
        if mode=='pause':b.p.manual(True)
        b.c.close()
        b.c.thread.start()
        reopen(b,live=False)
        b.c.visible=False
        host=Host(b,'new' if fault=='new' else 'old')
        host.phase='PRE_BOUND'
        orig=host.run
        start=[None]; hit=[]
        setprop=host.prop
        def prop(key,v):
            if start[0] is None:start[0]=b.t
            r=setprop(key,v)
            if host.phase=='PRE_BOUND':host.deadline=b.t+wait
            return r
        host.prop=prop
        def run(args,*a,**kw):
            rel=None if start[0] is None else round(b.t-start[0],3)
            if rel is not None and not hit:
                when=4.55 if fault.startswith('route_') else 17.0
                if rel>=when:
                    if fault in ('change_agent','route_agent'):
                        hit.append(rel);host.scope='different'
                    if fault in ('edit_profile','route_profile'):
                        hit.append(rel);b.p.save(A,'3'*64)
                    if fault=='counter_reset':
                        hit.append(rel);host.counter[0]=1
                    if fault=='route_fresh':
                        hit.append(rel);host.deadline=b.t
            rc,line=orig(args,*a,**kw)
            if rel is None:return rc,line
            if fault in ('duplicate','route_duplicate') and rel>=(4.55 if fault=='route_duplicate' else 17.0):
                if args[:2]==[axio.IP,'show-addr']:
                    if not hit:hit.append(rel)
                    return rc,line.replace(':tentative:',':duplicate:').replace(':ok:',':duplicate:')
            if host.phase=='BOUND' and host.xid==101:
                if args[0]=='/usr/bin/netstat':
                    if (fault=='no_route' or fault=='route_vanishes' and rel>=4.3 or
                        fault in ('route_appears','route_agent','route_profile','route_duplicate','route_fresh') and rel<4.3 or
                        fault=='one_full' and not 4.1<rel<4.3):
                        return 0,''
                    if fault=='one_empty' and not hit and 4.1<rel<4.3:
                        hit.append(rel);return 0,''
                if not hit and 4.1<rel<4.3:
                    if (fault=='read_dhcp' and args[0]=='/sbin/dhcpinfo' or
                        fault=='read_route' and args[0]=='/usr/bin/netstat' or
                        fault=='read_addr' and args[:2]==[axio.IP,'show-addr']):
                        hit.append(rel);return 124,''
            return rc,line
        host.run=run
        with host.wire():
            b.tick(55)
            if mode=='auto':
                dispatch(b,'poll')
            else:
                dispatch(b,'scan')
                dispatch(b,'join',A)
            first=b.events[-1][0]
            elapsed=round(b.t-start[0],3) if start[0] is not None else None
            initial_steps=list(host.ops)
            for _ in range(20):
                b.tick(4)
                dispatch(b,'poll')
            ok=bool(live(b,A))
            steps=list(host.ops)
            final=b.sample()
            paused=b.p.manual()
            early=any(k=='ready' and not (s.get('ack_match') and s.get('route') and s.get('port_valid') and
                      s.get('dhcp_recv',0)>s.get('dhcp_bad',0) and not s.get('tentative')) for k,s,_ in b.events)
            later=None
            if ok and (fault,wait) in MATRIX[:20]:
                host.next=C
                survey(b)
                dispatch(b,'join',C)
                later=bool(live(b,C))
            return dict(mode=mode,fault=fault,delay=wait,hit=hit,initial=first,duration=elapsed,
                        first_steps=initial_steps,steps=steps,live=ok,pause=paused,switch=later,
                        phase=final['lease'],received=final['dhcp_recv'],route=final['route'],
                        unconfirmed=bool(final.get('unconfirmed')),early=early)

if __name__=='__main__':
    for m in ['auto','manual','pause']:
        for f,t in MATRIX:
            print(json.dumps(case(m,f,t)),flush=True)
