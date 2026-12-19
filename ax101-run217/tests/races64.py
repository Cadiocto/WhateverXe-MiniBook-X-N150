"""A single contradictory sample must invalidate the boot witness permanently."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from boot64 import *
def test(when,change):
    with cold(delay=.6) as b:
        m=b.c
        original=b.now
        counter=0
        def flicker(*a):
            nonlocal counter
            s=original(*a)
            if s['epoch']==1:
                counter+=1
                if counter==when:
                    s.update(change)
            return s
        b.now=flicker
        dispatch(b,'poll')
        b.tick(2)
        dispatch(b,'poll')
        assert counter>=when
        return not live(b,A) and not set(b.steps)&{'drop','start','renew','cache','open'}
def main():
    fails=[]
    for when,change in itertools.product((1,2,3,4),({'agent_id':'substitute'},{'primary':True},
                                            {'client_attached':False},{'client_unsafe':True},
                                            {'managed':True},{'dhcp_sent':1},
                                            {'rcs':{'dhcp':2},'client_attached':False,'agent_id':'','lease':'UNKNOWN'})):
        result=test(when,change)
        desc=(when,next(iter(change)))
        if not result:fails.append(desc)
        print('RACE64',*desc,'PASS' if result else 'FAIL',flush=True)
    print('CONTRADICTIONS',len(fails),fails)
    if fails:sys.exit(1)
    print('RACES64=PASS 28')
if __name__=='__main__':
    assert __debug__ and sys.platform=='linux' and os.geteuid()
    main()
