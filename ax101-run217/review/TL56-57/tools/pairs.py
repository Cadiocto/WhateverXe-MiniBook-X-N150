"""Paired functional checks. Import the frozen TL55 model in its own interpreter."""
from pathlib import Path

import itertools,json,sys,traceback
if len(sys.argv)!=3: raise SystemExit('usage: pairs.py HOLD_DIR APP_DIR')
sys.path.insert(0,str(Path(sys.argv.pop(1)).resolve()/'tests'))
from core import A,B,C,D,axio,manager,scene,port,row,label
from fixtures import ap
if sys.argv[1:] or not __debug__: raise SystemExit('Use python3 -IB')
results=[]
def insist(value,msg):
    if not value: raise AssertionError(msg)
def capture(b):
    s=b.sample()
    return dict(net=label(s.get('net')),epoch=s.get('epoch'),lease=s.get('lease'),
        ready=manager.ready(s),ack_match=s.get('ack_match'),event=b.events[-1][0] if b.events else None,
        via=[label(n) for n in b.ops('wpa')],steps=list(b.steps),scans=len(b.ops('scan')),
        t=round(b.t,2),errors=[[v.get('stage'),v.get('rc')] for k,v in b.logs if k=='dhcp_error'])
def policy(b):
    insist(not b.c.prefs['switch'],'switch changed')
    insist(not b.ops('open'),'unauthorized open')
    insist(not (b.ops('radio_off') or b.ops('radio_on') or b.ops('leave')),'manual-only action')
def ready(b,n):
    s=b.sample()
    insist(s.get('net')==n,'wrong target')
    insist(manager.ready(s) and s['ack_match'] and s['ip'] and s['onlink'],'no current L3 proof')
    policy(b)
def enter(b,n,late=False):
    b.delay=9999 if late else .25
    b.run('join',n)
    insist(b.s.get('net')==n and b.ops('wpa')==[n] and 'start' in b.steps,'initial association')
    if late:
        insist(b.events[-1][0]=='dhcp_timeout' and b.s['lease']=='SELECTING','initial DHCP')
    else: ready(b,n)
    b.delay=.25
def execute(kind,key,body,*,auto=True,ext=False):
    r=dict(group=kind,id=key)
    try:
        with scene(auto=auto,external=ext) as b:
            try: body(b)
            finally: r['end']=capture(b)
        r['result']='PASS'
    except AssertionError as e:
        r.update(result='FAIL',why=str(e) or 'model assertion')
    except Exception as e:
        r.update(result='ERROR',why=type(e).__name__)
        traceback.print_exc()
    print(json.dumps(r,sort_keys=True),flush=True)
    results.append(r)

def loss(b):
    b.c.visible=bool(shown)
    b.c.settings.set('refresh',bool(refresh))
    enter(b,src,waiting)
    b.reply_after=3
    b.lose(keep,dst)
    if not auto:
        b.settle(4)
        insist(b.ops('wpa')==[src],'auto disabled but joined')
        b.choose(dst)
    b.settle(38)
    ready(b,dst)
    insist(b.ops('wpa')==[src,dst],'new WPA without consent')
    insist(b.steps.count('start')<=2 and b.steps.count('drop')<=2,'repeated DHCP')
for same,waiting,auto,shown,refresh,keep in itertools.product((0,1),repeat=6):
    src,dst=(B,A) if same else (C,B)
    key=f'loss.same{same}.pending{waiting}.auto{auto}.panel{shown}.refresh{refresh}.retain{keep}'
    execute('TL56-'+('retained' if keep else 'clear'),key,loss,auto=bool(auto))

def route(b):
    enter(b,src)
    first=b.sample()
    b.break_route(bool(wrong))
    broken=b.sample()
    insist(not broken['ack_match'] and broken['ack_id']==first['ack_id'] and
           broken['epoch']==first['epoch'],'bad setup')
    b.settle(185 if slow else 4)
    insist(b.ops('wpa')==[src],'roam on route change')
    if restored and b.s['net']==src and b.s.get('ip') and b.s['lease']=='BOUND':
        # Only the route comes back. Never replace the client's ACK or RUN.
        gw=first['gateway']
        b.s.update(gateway=gw,gateways=[gw],route=True)
    if renew: b.run('renew')
    else: b.choose(dst)
    ready(b,src if renew else dst)
    insist(b.ops('wpa')==([src] if renew else [src,dst]),'unexpected WPA')
for same,wrong,auto,renew,slow,restored in itertools.product((0,1),repeat=6):
    src,dst=(B,A) if same else (C,B)
    key=f'route.same{same}.wrong{wrong}.auto{auto}.renew{renew}.late{slow}.restored{restored}'
    execute('TL57-'+('restored' if restored else 'broken'),key,route,auto=bool(auto))

def web(b):
    enter(b,C)
    steps=list(b.steps)
    b.access=case
    r=b.check()
    insist(r['probe']==expected,'web outcome '+str(r['probe']))
    if case=='ok':
        insist(r.get('service_ok')==1 and r.get('web_ok',0)>0,'independent HTTPS')
    insist(b.steps==steps,'mutation after one probe')
    ready(b,C)
for case,expected in (('ok','internet'),('web','partial'),('wan','unreachable'),
                      ('nss','dns_down'),('vpn','other_route'),('portal','portal_possible')):
    execute('web','web.'+case,web,ext=True)

def forbidden(b):
    b.c.settings.set('refresh',bool(refresh))
    enter(b,C)
    b.c.last_radio=C
    b.s=port(None,b.s['epoch'])
    b.aps[:]=[row(D,'excellent'),row([C[0],C[1],'none'],'excellent')]
    b.settle(42)
    insist(b.ops('wpa')==[C],'unexpected WPA')
    policy(b)
for auto,refresh in itertools.product((0,1),repeat=2):
    execute('no-open',f'open.auto{auto}.refresh{refresh}',forbidden,auto=bool(auto))

def guard(b):
    enter(b,C,late=True)
    steps=list(b.steps)
    if other:b.client='another-process'
    else:b.s['managed']=True
    if renew:b.run('renew')
    else:b.run('join',B)
    insist(b.steps==steps,'changed foreign client')
    insist(not manager.ready(b.sample()),'unknown client accepted')
    policy(b)
for other,renew in itertools.product((0,1),repeat=2):
    execute('foreign',f'foreign.changed{other}.renew{renew}',guard)

def mobile(b):
    m=ap(41,C[0],'wpa')
    b.aps[:]=[row(A),row(B),dict(row(m),psk=True),row(D,'excellent')]
    key=b.p.get(C)
    enter(b,m,late=bool(late))
    b.run('join',B)
    ready(b,B)
    insist(b.p.get(C)==key and m[1] not in b.p.all(),'profile changed during BSSID rotation')
for late in (0,1):
    execute('mobile',f'mobile.pending{late}',mobile)
insist(len(results)==len(set(x['id'] for x in results))==144,'bad matrix size')
print('TOTAL',json.dumps(dict(app=axio.V,total=len(results),
    fail=[r['id'] for r in results if r['result']=='FAIL'],
    errors=[r['id'] for r in results if r['result']=='ERROR'])))
raise SystemExit(2 if any(r['result']=='ERROR' for r in results)
                 else int(any(r['result']=='FAIL' for r in results)))
