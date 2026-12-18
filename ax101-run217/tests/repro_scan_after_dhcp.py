import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'tests'))
from test_rc2 import live
from fixtures import Sim,A,E,row
import manager

with tempfile.TemporaryDirectory() as d:
    sim=Sim(d)
    m=sim.c
    m.settings.set('external',False)
    m.visible=True
    sim.s=live(A)
    m.aps=sim.aps
    m.scan_time=0
    m.stale=False
    def helper(name,**kw):
        r=sim.call(name,**kw)
        if name=='wpa':
            sim.s=live(E,2,lease='INIT_REBOOT')
        elif name=='fresh':
            sim.s=live(E,2,lease='SELECTING',ip=False,route=False,dhcp_recv=0)
        elif name=='scan':
            r['source']='umac'
        return r
    m.call=helper
    sim.run('join',E,'validpassword',True)
    print('after join:',sim.t,sim.events[-1][0], 'late=',m.late,'pause=',m.join_pause)
    # AP is still up but offers no lease. A new neighboring AP appears.
    sim.aps=[row(E),row(A)]
    before=len(sim.ops('scan'))
    for i in range(18):
        sim.tick(10)
        sim.run('poll')
        sim.run('scan')
    after=len(sim.ops('scan'))
    print('after three minutes, 18 polls and 18 manual scans:',sim.t,'scans=',after-before,
          'net=',sim.s['net'],'lease=',sim.s['lease'],'late=',m.late,'pause=',m.join_pause,
          'unusable_since=',m.unusable_since,'last event=',sim.events[-1][0])
    assert after>before, 'FAIL: no UMAC scan despite connected AP, refresh enabled and manual scan'
