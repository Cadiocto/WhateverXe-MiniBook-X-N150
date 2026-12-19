"""AX101 independent follow-up. Run under check.py in an isolated test directory."""
import sys,json,itertools,traceback
from pathlib import Path
from unittest.mock import patch
if len(sys.argv)!=3 or not __debug__: raise SystemExit('usage: python3 -IB transitions.py MODEL APP')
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
def one(variant,mode,dst):
    r=dict(id=f'{variant}.{mode}.{label(dst)}',mode=mode,target=label(dst),variant=variant)
    n=C if variant=='exact-edit' else ap(36,C[0]) if variant.startswith('rotated') else ap(36)
    guard=mode in ('busy','changed-agent')
    loss=mode.startswith(('auto','manual'))
    auto=mode.startswith('auto')
    retain=mode.endswith('retain')
    try:
        # Match the model's mobile subnet to the AP including when its MAC changes.
        with patch.object(test_rc5,'C',n),scene(auto=not mode.startswith('manual'),worker=True) as b:
            b.delay=.3
            b.aps[:]=[row(A),row(B),row(D),dict(row(n),psk=True)]
            dispatch(b,'scan')
            need(b.c.fresh(n),'source is not freshly visible')
            owners,choices=b.p.resolve(b.c.aps,b.p.all())
            if variant.startswith('rotated'):
                need(owners.get(tuple(n))==C and C in choices.get(tuple(n),()),'alias not available to the saved networks dialog')
            if variant=='unsaved':
                need(n[1] not in b.p.all() and tuple(n) not in owners and not choices.get(tuple(n)),'not a first join')
            before=b.p.get(C)
            dummy='synthetic-key-617'
            if variant=='rotated-edit':
                dispatch(b,'join_profile',n,C,dummy,True)
            elif variant=='rotated':
                dispatch(b,'join',n)
            else:
                dispatch(b,'join',n,dummy,variant!='unsaved')
            need(live(b,n) and 'start' in b.steps and 'ACK' in b.steps,'initial join, start or ACK')
            profile_ok=(n[1] in b.p.all())==(variant in ('saved','exact-edit'))
            edited=(b.p.get(C)!=before)
            profile_ok=profile_ok and (edited==variant.endswith('-edit'))
            r.update(initial=True,profile_ok=profile_ok,edited=edited)
            b.tick(4)
            dispatch(b,'poll')
            dispatch(b,'scan')
            need(live(b,n),'initial lease lost before case')
            client=(getattr(b.c,'pending_lease',None) or {}).get('client') or {}
            r.update(receipt=bool(client),origin=bool(client.get('origin')),exit=bool(client.get('exit')))
            start=len(b.steps)
            if guard:
                if mode=='busy': b.s['client_busy']=True
                else: b.client='other'
            if loss:
                b.lose(retain,dst,poll=False)
                b.s.update(ip=False,address='',ack_match=False,gateway='',gateways=[],route=False,onlink=False)
                for _ in range(10):
                    b.tick(4)
                    dispatch(b,'poll')
            before_click=b.steps[start:]
            automatic=live(b,dst)
            clicked=False
            if not automatic:
                b.tick(4)
                dispatch(b,'scan')
                need(b.c.fresh(dst),'destination not freshly visible')
                dispatch(b,'join',dst)
                clicked=True
            steps=b.steps[start:]
            done=live(b,dst)
            persisted=variant=='unsaved' and n[1] in b.p.all()
            r.update(auto=automatic,clicked=clicked,event=b.events[-1][0],final=done,
                     before_click=before_click,steps=steps,persisted=persisted)
            why=[]
            if not profile_ok or persisted: why.append('profile')
            if guard:
                if steps or done:why.append('unsupported client mutation')
            else:
                if auto!=automatic:why.append('automatic policy')
                if not auto and before_click:why.append('premature operation')
                if not done:why.append('destination not ready')
                if done and ('ACK' not in steps or 'start' not in steps):why.append('no fresh lease')
                if any(step in ('open','radio_off','radio_on') for step in steps):why.append('unauthorized radio action')
            r.update(result='FAIL' if why else 'PASS',why=why)
    except Exception as e:
        r.update(result='ERROR',why=type(e).__name__)
        traceback.print_exc()
    allrows.append(r)
    print(json.dumps(r,sort_keys=True),flush=True)
for variant in ('saved','unsaved','exact-edit','rotated','rotated-edit'):
    for mode,dst in itertools.product(('live','auto-retain','manual-retain','auto-free','manual-free'),(A,B)):
        one(variant,mode,dst)
    for mode in ('changed-agent','busy'):one(variant,mode,A)
errors=[r['id'] for r in allrows if r['result']=='ERROR']
fail=[r['id'] for r in allrows if r['result']=='FAIL']
print('TOTAL',json.dumps(dict(total=len(allrows),fail=fail,errors=errors)))
raise SystemExit(2 if errors else 1 if fail else 0)
