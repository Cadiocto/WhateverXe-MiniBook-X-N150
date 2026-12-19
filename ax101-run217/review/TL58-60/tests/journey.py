"""Run in a disposable unprivileged work directory on trusted code. No installer is run."""
import sys,json,itertools,traceback
from pathlib import Path
from unittest.mock import patch
if len(sys.argv)!=3 or not __debug__: raise SystemExit('usage: python3 -IB journey.py HOLD_DIR APP_DIR')
sys.path.insert(0,str(Path(sys.argv.pop(1)).resolve()/'tests'))
from core import A,B,C,D,Radio,scene,dispatch,row,manager,label
from fixtures import ap
import test_rc5
if sys.argv[1:]: raise SystemExit('bad args')
allrows=[]
def need(x,reason):
    if not x: raise AssertionError(reason)
def live(b,dst):
    s=b.sample()
    return bool(s['net']==dst and manager.ready(s) and s['ip'] and s['ack_match'] and s['onlink'] and s['route'])
def ownership(b):
    p=getattr(b.c,'pending_lease',None) or {}
    c=p.get('client') or {}
    return [int(bool(c)),int(bool(c.get('origin'))),int(bool(c.get('lost')))]
def advance(b,secs):
    # Keep the original RUN healthy and poll while the clock advances.
    for _ in range((secs-4)//5):
        b.tick(5)
        dispatch(b,'poll')
    b.tick(4+(secs-4)%5)
    dispatch(b,'scan')
def name(net):
    return 'rot' if net==ap(44,C[0]) else label(net)
def one(group,dst,keep,variant,age=0,rt=False,deny=''):
    r=dict(id=f'{group}.{variant}.s{age}.restart{int(rt)}.keep{int(keep)}.{label(dst)}.{deny or "normal"}',
           group=group,keep=bool(keep),target=label(dst),age=age,restart=rt,deny=deny)
    src={'orig':C,'rot':ap(44,C[0]),'manual':C,'open':D}[variant]
    automatic=group!='TL60'
    other=B if dst==A else A
    try:
        # Assign the mobile AP its own subnet even with a rotated BSSID.
        with patch.object(test_rc5,'C',src),scene(auto=automatic,worker=True) as b:
            b.delay=.2
            if variant=='manual':b.c.settings.profile(C,(False,0))
            b.aps[:]=[dict(row(src),psk=True) if src!=D else row(src),row(A),row(B)]
            dispatch(b,'scan')
            if src==D:dispatch(b,'join_open',src,False)
            else:dispatch(b,'join',src)
            need(live(b,src),'setup connection')
            need(b.s['address'].startswith('198.51.100.'),'mobile subnet')
            at=b.t
            r['mobile_proof']=ownership(b)
            if rt:
                b.c.close()
                b.c.thread.join(4)
                need(not b.c.thread.is_alive(),'worker not closed')
                b.p=type(b.p)(b.home)
                b.new()
                b.c.boot='d'*12
                dispatch(b,'poll')
                need(live(b,src),'working port after restart')
            advance(b,age or 10)
            need(live(b,src),'still live before transition')
            need(b.c.prefs['auto']==automatic and not b.c.prefs['switch'],'wrong policy')
            r['time_from_entry']=round(b.t-at,3)
            if age:
                need(b.c.fresh(other),'missing intermediate candidate')
                dispatch(b,'join',other)
                need(live(b,other),'first home switch failed')
                need(b.s['address'].startswith('192.0.2.'),'home subnet')
            r.update(proof=ownership(b),initial_steps=list(b.steps))
            before=len(b.steps)
            joins=len(b.ops('wpa'))
            b.reply_after=3
            b.lose(keep,dst,poll=False)
            # OI log pattern: the LIF may still have the DHCP flag and BOUND but no IP or gateway.
            b.s.update(ip=False,address='',ack_match=False,gateway='',gateways=[],route=False,onlink=False,client_attached=bool(keep))
            if src==D:b.aps[:]=[row(dst)]
            if deny=='changed-agent': b.client='other'
            if deny=='new-boot': b.c.boot='e'*12
            if deny=='managed':b.s.update(managed=True)
            if deny=='busy': b.s.update(client_busy=True)
            need(b.now()['lease']==('BOUND' if keep else 'UNKNOWN'),'loss fixture')
            for _ in range(10):
                b.tick(4)
                dispatch(b,'poll')
            r.update(auto=live(b,dst),after_loss=ownership(b),before_click=b.steps[before:],event=b.events[-1][0])
            if not r['auto']:
                b.tick(4)
                dispatch(b,'scan')
                if b.c.fresh(dst):
                    dispatch(b,'join',dst)
                    r.update(manual=live(b,dst),manual_event=b.events[-1][0])
                else:r.update(manual=False,manual_event='no_fresh_target')
            r.update(steps=b.steps[before:],joins=[name(q) for q in b.ops('wpa')[joins:]])
            need(not (b.ops('radio_off') or b.ops('radio_on') or b.ops('leave')),'unrequested reset')
            need(b.ops('open')==([D] if src==D else []),'open without approval')
            need(not b.c.prefs['switch'] and b.c.prefs['auto']==automatic,'policy changed')
            if deny:
                need(not r['steps'] and not r['auto'] and not r.get('manual'),'unverified client changed')
            else:
                if automatic:
                    need(r['auto'],'no automatic return')
                else:
                    need(not r['auto'] and not r['before_click'],'auto while disabled')
                    need(r.get('manual'),'explicit protected target unavailable')
                need(r['joins']==[name(dst)],'unexpected target or repeat')
                need(r['steps'].count('drop')<=1 and r['steps'].count('start')<=1,'repeated DHCP')
                need('ACK' in r['steps'],'no current ACK')
        r['result']='PASS'
    except AssertionError as e:
        r.update(result='FAIL',why=str(e) or 'model assertion')
    except Exception as e:
        r.update(result='ERROR',why=type(e).__name__)
        traceback.print_exc()
    allrows.append(r)
    print(json.dumps(r,sort_keys=True),flush=True)
for dst,keep,variant,rt in itertools.product((A,B),(0,1),('rot','orig'),(False,True)):
    one('TL58',dst,keep,variant,rt=rt)
for dst,keep,variant,age in itertools.product((A,B),(0,1),('rot','orig'),(119,120,121)):
    one('TL59',dst,keep,variant,age=age)
for dst,keep,variant in itertools.product((A,B),(0,1),('open','manual')):
    one('TL60',dst,keep,variant)
for variant,deny in itertools.product(('orig','rot'),('changed-agent','new-boot','managed','busy')):
    one('GUARD',A,1,variant,deny=deny)
errors=[r['id'] for r in allrows if r['result']=='ERROR']
fail=[r['id'] for r in allrows if r['result']=='FAIL']
print('TOTAL',json.dumps(dict(total=len(allrows),fail=fail,errors=errors)))
raise SystemExit(2 if errors else 1 if fail else 0)
