"""Diagnostic-only synthetic replay of RC4-TL42. No WLAN or external network needed.
Run with: /usr/bin/python3 -B replay_tl44.py /path/to/ax101-run217
Tests the mechanism and absence of evidence. No assertion requiring destructive
recovery from a single service failure. Do not retain old limitations as goals.
"""
from pathlib import Path
import tempfile,sys
from unittest.mock import Mock,patch
sys.path[:0]=[str(Path(sys.argv[1]).resolve()/n) for n in ('tests','app')]
from fixtures import Sim,A
from test_rc2 import live
import reach,manager
for kind in ('partial','gateway_down','dns_down','unreachable','internet'):
    with tempfile.TemporaryDirectory() as home:
        sim=Sim(home)
        m=sim.c
        m.prefs.update(enabled=True,external=True,auto=True,switch=False,refresh=False)
        sim.s=live(A,epoch=4,port_valid=True,dns_match=False)
        w=m.watch
        w.reset(reach.identity(sim.s))
        for i in range(7):
            sim.t=31*i
            w.busy=True
            a,b=('internet','unknown') if kind=='partial' else (kind,kind)
            w.out.put((w.ticket,dict(probe=kind,first=a,last=b,count=2),sim.t-.2))
            w.tick(sim.s,True,Mock())
            m.idle(m.seq,sim.s)
        print('input',kind,'seconds',sim.t,'local',manager.ready(sim.s),'watch',w.status,'failures',w.failures,'prolonged',w.prolonged(),'mutations',sim.muts())
        assert not sim.ops('open') and not sim.ops('radio_off') and not sim.ops('radio_on')
        if kind in ('partial','internet'):
            assert not sim.muts()
with tempfile.TemporaryDirectory() as home:
    sim=Sim(home)
    w=sim.c.watch
    state=live(A,epoch=4,port_valid=True)
    w.reset(reach.identity(state))
    sink=Mock()
    # Deterministic publication delay comparable to a blocking scan
    sim.t=2
    w.busy=True
    w.out.put((w.ticket,dict(probe='internet',count=2,first='internet',last='internet'),0))
    sim.t=12.8
    w.tick(state,True,sink)
    print('synthetic completed at 2 s, consumed at 12.8 s: logged ms',sink.call_args.kwargs['ms'],'status timestamp',w.last)
    s2=dict(state,epoch=5,started_ns=500)
    w.busy=True
    w.out.put((w.ticket,dict(probe='internet'),12.8))
    with patch('reach.threading.Thread.start'):
        w.tick(s2,True,Mock())
    assert w.status!='internet'
    print('positive control: late old-epoch success discarded')
