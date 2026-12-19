"""Reproduce the two RUN010 observations using synthetic inputs only.
Use python3 -B tl_checks.py /path/to/unpacked-run010 [--expect-fixed].
The optional switch supports decision fields late_intervals and tail_within_resolution.
If the API or raw/statistical fields change, port the checks to the new API.
"""
from pathlib import Path
import argparse,sys
from fractions import Fraction

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("tree",type=Path)
parser.add_argument("--expect-fixed",action="store_true")
args=parser.parse_args()
sys.path.insert(0,str(args.tree.resolve()/'gpu-n150'/'run010'))
from test_lease10 import make,activate,close,RESTORE,finish,screen as console
from test_timing10 import segments,screen
from panel import physical

errors=[]
def check(value,name):
    if not value:
        errors.append(name)

def requested(l,stage):
    b=l.hand.journal.original
    return (l.claim(stage),{'gop_verified':b,'brightness_verified':b.duty}.get(stage,True))

def trial(label,replies):
    l,p,a,b,row=make()
    activate(l)
    n=0
    if label=='pending':
        t=p.submit(*row)
        p.decoded(t)
        p.present(t,b,1,row[3])
        l.stop()
        try:
            old=requested(l,'writers_drained')
        except ValueError:
            old=None
        if old is not None:
            try:l.release(*old)
            except ValueError as err:print('busy control rejected:',str(err))
            else:errors.append("busy release")
        for event in ('render','idle'):p.signal(t,event)
        p.retire(t,invalidated=True)
        close(l,a,b)
        saved=[] if old is None else [old]
    else:
        stages=RESTORE[:2]+l.hand.pending+tuple(reversed(l.chain.pending))+RESTORE[2:]
        check(len(stages)==15,"stages")
        saved=[]
        for k in stages[:replies]:
            try:saved.append(requested(l,k))
            except ValueError:break
        l.stop()
        close(l,a,b)
    for old in saved:
        try:l.release(*old)
        except ValueError:break
        n+=1
    print(label,'old responses accepted',n,'of',replies,'state',l.owner)
    check(n==(0 if args.expect_fixed else replies),label)
    if not args.expect_fixed and replies==15:
        check(l.owner=='restored in memory','pre-captured sequence')

for owner in (('plane',),('composition',)):
    l,p,a,b,row=make(owner=owner)
    activate(l)
    l.stop()
    close(l,a,b)
    finish(l)
    check(l.owner=='restored in memory',str(owner))
print('Fresh, ordered restoration control: two paths checked')
trial('before-stop',1)
trial('pending',1)
trial('before-stop-full',15)

for n,d,oldcount in [(24,1,16),(25,1,0),(30,1,10),(50,1,0),(60,1,40),
                      (24000,1001,8),(30000,1001,20),(60000,1001,20)]:
    f=round(Fraction(n,d))
    a,b=segments()
    exact=Fraction(1000000*d,n)
    for r in (a,b):
        r.update(fps=[n,d],video=[[0,0,0],[f,0,0]],frame_us=[round(j*exact) for j in range(f+1)])
        r['cpu_us'][-1][0]=r['frame_us'][-1]
    result=screen(a,b)
    q=result['trial']
    print(f"{n}/{d}: ideal rounded timestamps; over_period={q['over_period']}/{f}",
          "tail_within_period=",q['tail_within_period'],'clean=',result['clean'])
    check(result['clean'] and result['gpu_execution']=='UNVERIFIED','clean and execution')
    expected=0 if args.expect_fixed else oldcount
    late=q.get('late_intervals',q['over_period']) if args.expect_fixed else q['over_period']
    within=q.get('tail_within_resolution',q['tail_within_period']) if args.expect_fixed else q['tail_within_period']
    check(late==expected and within==(expected==0),str(n))
    b['frame_us'][4]+=10000
    delayed=screen(a,b)['trial']
    delayed_within=delayed.get('tail_within_resolution',delayed['tail_within_period'])
    late_control=delayed.get('late_intervals',delayed['over_period'])
    check(not delayed_within and late_control>0,'10 ms delay '+str(n))
    b['video'][-1][1:]=[1,2]
    check(not screen(a,b)['clean'],'loss and corruption '+str(n))
print('Controls with +10000 us, loss and corruption checked for eight rates')
for owner in (('plane',),('composition',)):
    for y in range(1200):
        for x in range(1920):
            p=physical(x,y,owner)
            if p!=(1199-y,x) or console.transform('panel-absolute',*p)!=(x,y):
                raise ValueError((owner,x,y,p))
    print(owner[0],': 2304000/2304000 pixel pairs and inverse OK')
if errors:raise SystemExit('Differences to investigate: '+repr(errors))
print('PASS: '+('fixed criteria' if args.expect_fixed else 'RUN010 observations reproduced; defects still present'))
