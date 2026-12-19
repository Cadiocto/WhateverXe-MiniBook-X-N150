"""Measure simulated iwx and independent local application traffic separately."""
import sys,pathlib,subprocess,tempfile,time,random,secrets,threading,ssl,contextlib
import json,socketserver,http.server
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from paths62 import A,B,C,D,U,M,scene,entry,live,dispatch,row,test_rc5,K,manager
from journey60 import settle,check,request,survey
from route62 import obstruct
from tl57_paths import go,lost
from journey57 import expected

class OneUse(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        value=self.server.unused.pop(self.path,None)
        assert value and self.headers.get('Cache-Control')=='no-cache'
        self.send_response(200)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(value)))
        self.end_headers()
        self.wfile.write(value)

# A separate ordinary process, stock TLS validation with a TEMPORARY trust
# anchor and fresh system getaddrinfo. No hooks into Manager or its resolvers.
client="""
import sys,ssl,http.client,hashlib,time,socket
ca,port,token=sys.argv[1:]
now=time.monotonic()
addresses=socket.getaddrinfo('localhost',int(port),type=socket.SOCK_STREAM)
assert addresses and all(item[-1][0] in ('127.0.0.1','::1') for item in addresses)
c=http.client.HTTPSConnection('localhost',int(port),timeout=4,context=ssl.create_default_context(cafile=ca))
c.request('GET',token,headers={'Cache-Control':'no-cache','Connection':'close'})
r=c.getresponse()
assert r.status==200 and r.getheader('Cache-Control')=='no-store'
b=r.read()
print(hashlib.sha256(b).hexdigest(),len(b),round((time.monotonic()-now)*1000,3))
"""
@contextlib.contextmanager
def endpoint():
    import hashlib
    with tempfile.TemporaryDirectory() as h:
        pem,key=h+'/cert',h+'/key'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost',
            '-keyout',key,'-out',pem],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(pem,key)
        with socketserver.TCPServer(('127.0.0.1',0),OneUse) as peer:
            peer.socket=ctx.wrap_socket(peer.socket,server_side=True)
            peer.unused={}
            th=threading.Thread(target=peer.serve_forever,args=(.05,),daemon=True)
            th.start()
            def fetch():
                token='/'+secrets.token_hex(18)
                body=secrets.token_bytes(16384)
                peer.unused[token]=body
                sha,size,ms=subprocess.check_output([sys.executable,'-IB','-c',client,pem,str(peer.server_address[1]),token],
                        text=True,timeout=10).split()
                assert not peer.unused and int(size)==len(body) and sha==hashlib.sha256(body).hexdigest()
                return dict(local_nss=True,local_tls_ms=float(ms),body=int(size))
            try:yield fetch
            finally:
                peer.shutdown()
                th.join(3)

def name(n):
    return ['A','B','C','Cprime','once'][[A,B,C,M,U].index(n)]

def step(b,dst,fetch,choice='click',fault='ok',edit=False):
    m=b.c
    src=b.s['net']
    m.settings.set('external',False)
    before=b.sample()
    assert manager.ready(before) and src!=dst
    survey(b)
    if dst==U:
        b.aps.append(dict(row(U),psk=True))
        b.tick(4)
        dispatch(b,'scan')
    events=[]
    old_call=m.call
    old_reply=b.reply
    frames=[]
    def ack():
        old_reply()
        events.append(('ACK',round(b.t-t,3)))
        if fault in ('simple','persistent') and len([k for k,_ in events if k=='ACK'])==1:
            b.break_route()
    def trace(n,**kw):
        r=old_call(n,**kw)
        if n in ('wpa','drain','fresh','renew','scan'):
            events.append((n,round(b.t-t,3)))
        if n=='status':
            s=r['state']
            if s.get('net')==dst:
                rec=(s.get('port_valid'),s.get('lease'),s.get('ip'),s.get('ack_match'),s.get('route'))
                if not frames or rec!=frames[-1][1]:frames.append((round(b.t-t,3),rec))
        return r
    old_os=b.run_os
    if fault in ('simple','persistent'):obstruct(b,fault)
    b.reply=ack
    m.call=trace
    i=len(b.steps)
    b.delay=.3
    t=b.t
    rt=time.monotonic()
    with patch.object(test_rc5,'C',dst if dst in (M,U) else C):
        if choice!='click':
            b.lose(choice=='retain',dst,poll=False)
            b.s.update(ip=False,address='',ack_match=False,gateway='',gateways=[],route=False,onlink=False)
            dispatch(b,'poll')
        elif dst==U:dispatch(b,'join',U,K,False)
        elif dst==M and edit:dispatch(b,'join_profile',M,C,K,True)
        else:dispatch(b,'join',dst)
        if fault in ('simple','persistent'):assert not live(b,dst)
        for _ in range(52):
            if live(b,dst):break
            assert m.watch.status!='internet'
            b.tick(1)
            dispatch(b,'poll')
    assert live(b,dst),(choice,fault,b.steps[i:],b.events[-1][0])
    s=b.sample()
    actions=b.steps[i:]
    assert s['epoch']==before['epoch']+1 and s['ack_id']!=before['ack_id']
    assert s.get('lease')=='BOUND' and s['onlink'] and s['route'] and s['ack_address_match']
    required=([] if choice=='free' else ['drop'])+['wpa','cache','start','ACK']
    if fault in ('simple','persistent'):required+=['renew','ACK']
    if fault=='persistent':required+=['drop','cache','start','ACK']
    assert actions==required,(actions,required)
    assert m.pending_lease['confirmed'] and not m.pending_lease['client']['lost']
    path=fault if fault in ('both','ok') else 'ok'
    m.watch.probe=lambda a:request(b,a,path)
    m.settings.set('external',True)
    dispatch(b,'poll')
    settle(b)
    result=check(b,dst,s,path)
    assert result['result']=='internet' and result['web_ok']>=1 and result['nss_ok']
    assert result['neighbour']=='protected' and min(result['delta_ipackets'],result['delta_opackets'])>0
    payload=fetch()
    assert b.steps[i:]==required and not m.prefs['switch']
    print('TRANSFER62',json.dumps(dict(source=name(src),target=name(dst),mode=choice,fault=fault,
        generation=s['epoch'],seq=m.seq,model_s=round(b.t-t,3),wall_ms=round(1000*(time.monotonic()-rt),2),
        same_address=s['address']==before['address'],new_transaction=True,events=events,states=frames,
        actions=actions,extra_dhcp=actions.count('renew')+actions.count('start')-1,manual_help=0,
        radio_reset=0,incorrect=0,watch=result,loopback=payload)),flush=True)
    b.reply=old_reply
    b.run_os=old_os
    m.call=old_call

def walk(fetch):
    with scene(worker=True) as b:
        b.c.visible=False
        for dst in (C,B,C,A,B,A,M,B,M,A,U,B):
            step(b,dst,fetch,edit=True)
        for seed in (101,217,6201):
            rng=random.Random(seed)
            print('SEED62',seed)
            for _ in range(12):
                dst=rng.choice([n for n in (A,B,C,M) if n!=b.s['net']])
                step(b,dst,fetch,fault=rng.choice(['ok','both']),edit=bool(rng.randrange(2)))
        assert U[1] not in b.p.all() and M[1] not in b.p.all()
    for variant in (C,M,U):
        for dst in (A,B):
            for mode in ('retain','free'):
                with scene(worker=True) as b:
                    b.c.visible=False
                    step(b,variant,fetch,edit=True)
                    step(b,dst,fetch,mode)
    for fault in ('simple','persistent'):
        for dst in (A,B):
            with scene(worker=True) as b:
                b.c.visible=False
                step(b,C,fetch)
                step(b,dst,fetch,fault=fault)

def controls():
    for fault in ('simple','persistent'):
        for mode in ('wait','renew','power'):
            with scene() as b:
                b.c.visible=False
                go(b)
                lost(b,A)
                b.run()
                assert live(b,A)
                b.break_route()
                obstruct(b,fault)
                assert not manager.ready(b.sample())
                i=len(b.steps)
                t=b.t
                if mode=='renew':b.run('renew')
                if mode=='power':
                    b.run('power_off')
                    b.run('power_on')
                for _ in range(44):
                    if live(b,A):break
                    b.tick(1)
                    b.run()
                actions=b.steps[i:]
                assert live(b,A),(mode,fault,actions)
                assert request(b,b.sample(),'ok')['probe']=='internet'
                if mode=='wait':assert 'wpa' not in actions and 'radio_off' not in actions
                print('CONTROL62',fault,mode,round(b.t-t,3),actions,flush=True)
    with scene() as b:
        b.delay=9999
        b.run('join',C)
        b.settle(180)
        assert not manager.ready(b.sample()) and b.steps.count('start')==1 and 'renew' not in b.steps
        assert 'dhcp_timeout' in [k for k,s,e in b.events]
        print('NO_DHCP62=PASS',b.steps)
    for f in ('wan','dns','nss','redirect','tls','both','web','rx'):
        with scene() as b:
            go(b)
            i=len(b.steps)
            for j in range(12):
                assert request(b,b.sample(),f)['probe']==expected[f]
                b.tick(30)
                b.run()
            assert not b.steps[i:] and b.s['net']==C and not b.c.prefs['switch']
            print('STATIC62',f,expected[f],12)

if __name__=='__main__':
    assert __debug__
    controls()
    with endpoint() as fetch:walk(fetch)
    print('TRAFFIC62=PASS 80')
