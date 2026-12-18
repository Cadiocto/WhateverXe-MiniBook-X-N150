"""Additional RC3 repeatability checks. No system devices. Pass the ax101-run217 source path."""
import os,sys,threading,gc,unittest
from pathlib import Path
src=Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(src/'tests'))
from test_stability import Stability as Harness
from fixtures import A,B,D,ap,row,manager,storage
from test_rc2 import live

def main():
    owner=Harness()
    try:
        s=owner.setup_sim()
        start=(len(os.listdir('/proc/self/fd')),threading.active_count())
        if '--duplicates' in sys.argv:
            # Add two historical address records with the same effective key.
            for addr in (70,71):
                s.p.save(ap(addr,A[0]),s.p.get(A))
            print('TL31_STRESS group=3')
        refs=s.p.all()
        ops=0
        for i in range(500):
            s.run('power_off')
            active=ap(i+100,A[0])
            different=ap(i+1800,A[0],'none')
            s.aps=[row(D),row(different,'excellent'),dict(row(active,'weak'),psk=True)]
            s.run('power_on')
            assert s.s['net']==active and s.events[-1][0]=='ready',i
            assert not s.ops('open') and len(s.ops('wpa'))==1
            s.aps=[row(D),row(different),row(B)]
            s.s=live(None,s.s['epoch'],ip=False,route=False,parked=True,mlme=1,published=0)
            s.scan_rc=16
            s.run()
            assert len(s.ops('wpa'))==1 and not s.ops('open')
            s.tick(5)
            s.scan_rc=0
            s.run()
            assert s.s['net']==B and s.ops('wpa')==[active,B]
            assert not s.ops('open') and storage.Profiles(s.home).all()==refs
            assert sum(k=='lost' for k,v in s.logs)==1
            ops+=len(s.actions)
            s.actions.clear()
            s.events.clear()
            s.logs.clear()
        gc.collect()
        end=(len(os.listdir('/proc/self/fd')),threading.active_count())
        assert end==start,(start,end)
        print('RC3_REPEAT=PASS 500 OFF/ON, 500 rotating BSSIDs, 500 lost links, 500 busy scans, 1000 WPA, 0 automatic open')
        print('Synthetic helper calls',ops,'process FD/threads before/after',start,end)
    finally:
        owner.doCleanups()

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('run without optimization')
    main()
