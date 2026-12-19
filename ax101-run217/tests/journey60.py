"""Directed real worker transitions. All RF, route, DHCP and HTTPS peers are models."""
import pathlib,sys,threading,itertools,json
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from paths60 import scene,enter,A,B,C,D,M,dispatch,away,lost,manager,row
from journey57 import request,expected,reach,wait_until
import test_rc5

nodes=[A,B,C,M]
def label(n):return ['A','B','C','Cprime'][nodes.index(n)]
def survey(b):
    b.aps[:]=[dict(row(n),psk=True) for n in nodes]+[row(D,'excellent')]
    b.tick(4)
    dispatch(b,'scan')
    assert b.c.source=='umac' and b.c.prefs['refresh'] and not b.c.prefs['switch']

def settle(b):
    w=b.c.watch
    for _ in range(5):
        if w.busy:wait_until(lambda:not w.out.empty())
        dispatch(b,'poll')
        if not w.busy and w.last is not None:return
    raise AssertionError('unsettled probe')

def check(b,dst,state,fault):
    w=b.c.watch
    assert w.key==reach.identity(state) and not w.details.get('delayed')
    key,s,e=b.events[-1]
    result=manager.measurement(s,key,e)
    assert w.status==expected[fault]==result,(fault,w.status,result,key)
    assert s['net']==dst and e['measurement']==w.stamp()
    assert manager.measurement(s,key,dict(e,probe_age=reach.MAX_AGE+1)) is None
    d=w.details
    if fault=='ok':
        assert d['service_ok']==1 and d['web_ok']>=1 and d['nss_ok'] and d['neighbour']=='protected',d
    if fault=='web':assert d['service_ok']==1 and not d['web_ok']
    if fault=='both':assert not d['service_ok'] and d['web_ok']
    return dict(result=result,**{k:d.get(k) for k in ('gw_path','neighbour','nss_ok','service_ok','web_ok',
                        'primary_web','backup_web','direct_ok','delta_ipackets','delta_opackets')})

def journey():
    walk=[B,A,C,A,M,B,C,B,M,C,M,A]
    assert set(zip(map(label,[A]+walk),map(label,walk)))==set(itertools.permutations(map(label,nodes),2))
    with scene(worker=True) as b:
        m=b.c
        m.visible=False
        hits=[]
        def probe(s):
            hits.append((s['epoch'],s['net']))
            return request(b,s,fault)
        m.watch.probe=probe
        i=0
        for age,fault in zip((4,119,120,121,300,3601,6,40,90,600),
                             ('ok','both','web','nss','tls','vpn','redirect','arp','late_dns','dns')):
            for dst in walk:
                i+=1
                src=b.s['net']
                prev=b.sample()
                m.settings.set('external',False)
                b.tick(age)
                survey(b)
                n=len(b.steps)
                t=b.t
                b.delay=(.2,.9,2.4)[i%3]
                with patch.object(test_rc5,'C',M if dst==M else C):
                    dispatch(b,'join',dst)
                s=b.sample()
                seq=m.seq
                assert manager.ready(s) and s['net']==dst and s['epoch']==prev['epoch']+1,(i,b.steps[n:],b.events[-1][0])
                assert s['lease']=='BOUND' and s['ack_match'] and s['port_valid'] and s['route']
                assert (s['address']==prev['address'])==((src in (A,B))==(dst in (A,B)))
                assert m.pending_lease['client']['origin'] and not m.pending_lease['client']['lost']
                assert b.steps[n:]==['drop','wpa','cache','start','ACK']
                assert not m.visible and m.prefs['auto']
                calls=len(hits)
                m.settings.set('external',True)
                dispatch(b,'poll')
                settle(b)
                auto=check(b,dst,s,fault)
                dispatch(b,'check')
                settle(b)
                manual=check(b,dst,s,fault)
                assert auto==manual and hits[calls:]==[(s['epoch'],dst)]*2,(auto,manual,hits[calls:])
                assert b.steps[n:]==['drop','wpa','cache','start','ACK']
                print('TRAFFIC60',json.dumps(dict(seq=seq,index=i,src=label(src),dst=label(dst),run=s['epoch'],
                    elapsed=round(b.t-t,3),age=age,delay=b.delay,same_ip=s['address']==prev['address'],
                    port=s['port_valid'],lease=s['lease'],route=s['route'],ack=s['ack_match'],fault=fault,
                    actions=b.steps[n:],watch=auto,button=manual,gtk=manual['result'])),flush=True)
        assert i==120 and b.p.get(C)=='1'*64 and M[1] not in b.p.all()

def stale(src,dst):
    with scene(worker=True) as b:
        w=b.c.watch
        survey(b)
        if src!=A:
            with patch.object(test_rc5,'C',M if src==M else C):
                dispatch(b,'join',src)
            survey(b)
        assert b.s['net']==src and manager.ready(b.sample())
        waiting=threading.Event()
        release=threading.Event()
        def delayed(s):
            if s['net']==src:
                waiting.set()
                if not release.wait(5):raise AssertionError('delayed timeout')
                return dict(probe='internet',delayed=True)
            return request(b,s,'web')
        w.probe=delayed
        b.c.settings.set('external',True)
        dispatch(b,'poll')
        assert waiting.wait(3)
        idx=len(b.events)
        old=b.sample()
        try:
            with patch.object(test_rc5,'C',M if dst==M else C):
                dispatch(b,'join',dst)
            assert b.s['net']==dst and manager.ready(b.sample())
        finally:release.set()
        settle(b)
        s=b.sample()
        assert old['address']==s['address']
        assert not any(e.get('probe_details',{}).get('delayed') or
            state.get('net')==dst and e.get('internet')=='internet' for k,state,e in b.events[idx:])
        check(b,dst,s,'web')
        print('DELAYED60',label(src),label(dst),'same IP',w.status,flush=True)

def cold(src):
    # No live port, no previous lease receipt, a stronger untrusted AP.
    with scene(worker=True) as b:
        m=b.c
        m.close()
        m.guard_path.unlink()
        b.s=test_rc5.port(None,1)
        b.aps[:]=[row(D,'excellent'),dict(row(src),psk=True)]
        b.delay=.2
        m=b.new()
        m.boot='d'*12
        m.visible=False
        assert m.pending_lease is None
        m.watch.probe=lambda s:request(b,s,'ok')
        m.settings.set('external',True)
        path=[src,B if src!=B else A,A if src!=B else B]
        for i,dst in enumerate(path):
            n=len(b.steps)
            with patch.object(test_rc5,'C',M if dst==M else C):
                if not i:dispatch(b,'poll')
                else:away(b,dst)
            settle(b)
            s=b.sample()
            assert manager.ready(s) and s['net']==dst and s['ack_match'] and s['onlink']
            assert b.steps[n:]==(['drop'] if i else [])+['wpa','cache','start','ACK'],b.steps[n:]
            assert m.pending_lease['client']['origin'] and not m.prefs['switch']
            auto=check(b,dst,s,'ok')
            dispatch(b,'check')
            settle(b)
            manual=check(b,dst,s,'ok')
            assert manual==auto
            print('COLD60',label(src),i,label(dst),s['lease'],s['route'],s['port_valid'],m.seq,auto,flush=True)
        assert not any(b.ops(x) for x in ('open','renew','radio_on','radio_off'))
        assert M[1] not in b.p.all()

def occupied():
    # A fallback from a source without a START receipt must never
    # issue an unqualified fresh after the radio has switched.
    with scene(worker=True) as b:
        b.aps[:]=[row(A),row(B)]
        dispatch(b,'scan')
        b.c.record(b.c.seq,b.now(),True,True)
        assert not b.c.pending_lease.get('client')
        old=b.c.call
        calls=[]
        def intercept(name,**kw):
            if name=='wpa':
                r=old(name,**kw)
                b.s.update(lease='SELECTING',rcs={'dhcp':0},dhcp_sent=1)
                b.client='other'
                return r
            if name=='fresh':calls.append('empty_proof' in kw)
            return old(name,**kw)
        b.c.call=intercept
        dispatch(b,'join',B)
        assert b.steps==['drop','wpa'] and calls==[True] and not manager.ready(b.sample()),(b.steps,calls)
        assert b.events[-1][0]=='conflict'
        print('OCCUPIED60=PASS independently refused by helper')

if __name__=='__main__':
    assert __debug__
    occupied()
    for src in nodes:cold(src)
    journey()
    for src,dst in ((A,B),(B,A),(C,M),(M,C)):stale(src,dst)
    print('JOURNEY60=PASS 120 directed, 4 delayed')
