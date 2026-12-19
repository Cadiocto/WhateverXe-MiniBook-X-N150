"""Paired deterministic inputs, real scheduling/lease and web decisions, no real AP."""
import sys,tempfile,statistics,math
from unittest.mock import patch
from pathlib import Path
src=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(src/'tests'),str(src/'app')]
from fixtures import Sim,A,B,C,D,row
from test_rc2 import live
import reach,axio
old='1.4.9 ' in axio.V
assert old or '1.4.13 ' in axio.V
def show(name,values):
    x=sorted(values)
    print(axio.V,name,len(x),'median=%.3f p95=%.3f max=%.3f'%(statistics.median(x),x[math.ceil(.95*len(x))-1],x[-1]))
def net(n,g):
    pre='192.0.2.' if n!=C else '198.51.100.'
    return live(n,epoch=g,ack_id=str(g),port_valid=True,address=pre+'7',
                gateway=pre+'1',gateways=[pre+'1'],lease_id='L'+str(g))
with tempfile.TemporaryDirectory() as home:
    b=Sim(home)
    m=b.c
    m.prefs.update(external=False,refresh=False,switch=False)
    b.s=net(A,1)
    m.record(m.seq,b.s,True,True)
    ops=[]
    def io(name,**kw):
        g=b.s['epoch']
        if name=='status':
            return dict(rc=0,state=b.s)
        ops.append(name)
        if name=='scan':
            b.tick(4.0)
            return dict(rc=0,source='foreground',aps=[row(target),row(D,'excellent')])
        if name=='drain':
            b.tick(.18)
            b.s.update(ip=False,route=False,lease='UNKNOWN',ack_match=False)
            return dict(rc=0,proof='simulated')
        if name=='wpa':
            b.tick(.35+.1*(i%3))
            b.s=net(target,g+1)
            b.s.update(ip=False,route=False,lease='INIT',ack_match=False)
        elif name=='fresh':
            b.tick(3.9+.3*(i%5))
            b.s=net(target,g)
        elif name in ('radio_off','radio_on'):
            b.tick(.22 if name=='radio_off' else .17)
            b.s=live(None,g,running=False,ip=False,route=False,port_valid=False,
                     survey=dict(disabled=name=='radio_off',device_running=False))
        else:
            raise AssertionError(name)
        return dict(rc=0)
    m.call=io
    def transport(s,h,ip):
        if h in reach.HOSTS:
            if scenario==0:return 'internet'
            if scenario==1:return 'internet' if h==reach.HOSTS[0] else 'unknown'
            if scenario==2:return 'unknown'
            return 'internet'
        return 'internet' if scenario!=3 else 'unreachable'
    for mode in ('manual','off_on'):
        times=[]
        mismatch=fp=fn=0
        for i,target in enumerate([B,C,A,C,B,A]*20):
            start=b.t
            ops.clear()
            if mode=='manual':
                m.stale=False
                m.aps=[row(target)]
                m.scan_time=b.t
                b.run('join',target)
                assert ops==([] if old else ['drain'])+['wpa','fresh'],ops
            else:
                b.run('power_off')
                b.run('power_on')
                assert ops==['radio_off','radio_on','scan','wpa','fresh'],ops
            assert b.events[-1][0]=='ready' and b.s['net']==target
            times.append(b.t-start)
            scenario=i%4
            with patch('reach.sys.platform','sunos5'),patch('reach.system',return_value='8.8.8.8'), \
                    patch('reach.command',return_value=(0,'')),patch('reach.servers',return_value=['192.0.2.9']), \
                    patch('reach.route',return_value='iwx'),patch('reach.resolve',return_value='8.8.8.8'), \
                    patch('reach.tls',side_effect=transport),patch('reach.connect',side_effect=AssertionError()):
                r=reach.check(b.s)
            if r['probe']=='internet' and scenario==3:fp+=1
            if r['probe']!='internet' and scenario!=3:fn+=1
        show(mode+'_local_ready_s',times)
        print('local_fail=0 web_false_positive=%d web_false_negative=%d/%d'%(fp,fn,len(times)))
        assert (fp,fn)==(0,60 if old else 0)
    print('PAIRED_TIMING=PASS synthetic fixed costs. No RF, no measured speedup.')
