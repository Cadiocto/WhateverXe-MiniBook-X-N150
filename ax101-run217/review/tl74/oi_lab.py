"""Opt-in userland lab, outside the installer and CI. No network reconfiguration.
A separate test server supplies its own DHCP event feed. See NATIVE-RU.md.
"""
import argparse,http.server,ipaddress,json,os,re,secrets,socket,ssl,subprocess,sys,time
from pathlib import Path
import http.client
SCENARIOS=('cold','silent','cached','switch','overlap','route-loss','ap-loss')
NAME='proof.ax101.test'
PORT=8443
NET=ipaddress.ip_network('10.217.0.0/16')
def require(test,reason):
    if not test:raise ValueError(reason)
def cmd(*args):
    try:
        p=subprocess.run(args,timeout=2,capture_output=True,text=True,errors='replace',
                         env={'PATH':'/usr/bin:/usr/sbin:/sbin','LC_ALL':'C'})
        return [p.returncode,p.stdout.strip(),p.stderr.strip()]
    except (OSError,subprocess.TimeoutExpired) as e:
        return [124,'',type(e).__name__]
def emit(log,kind,**data):
    log.write(json.dumps(dict(kind=kind,at=time.time(),tick=time.monotonic(),**data),sort_keys=True)+'\n')
    log.flush()
def sample(link,peer):
    t=time.time()
    data={}
    def read(k,*args):
        data[k]=cmd(*args)
        return data[k][1]
    read('before','/sbin/dhcpinfo','-i',link,'Xid')
    info=read('flags','/usr/sbin/ifconfig',link,'inet')
    objects=read('addr','/usr/sbin/ipadm','show-addr','-p','-o','ADDROBJ,TYPE,STATE,ADDR,CURRENT,PERSISTENT')
    dhcp=read('dhcp','/usr/sbin/ifconfig',link,'dhcp','status')
    routes=read('routes','/usr/bin/netstat','-rn','-f','inet')
    path=read('path','/usr/sbin/route','-n','get',peer)
    for k in ('Yiaddr','Router','DNSserv','Xid'):read(k,'/sbin/dhcpinfo','-i',link,k)
    return parse(link,objects,info,dhcp,routes,path,data,t)
def parse(link,objects,info,dhcp,routes,path,data,t):
    rows=[z.split(':') for z in objects.splitlines() if z.startswith(link+'/') and ':dhcp:' in z]
    item=rows[0] if len(rows)==1 and len(rows[0])==6 else ['']*6
    ip=item[3].split('/')[0]
    counters=[z.split()[1:5] for z in dhcp.splitlines() if z.split()[:1]==[link]]
    state=counters[0] if len(counters)==1 and len(counters[0])==4 else ['']*4
    flags=re.search(r'<([^>]+)>',info)
    flags=flags[1].split(',') if flags else []
    defaults=[z.split() for z in routes.splitlines() if z.split()[:1]==['default']]
    gateway=defaults[0][1] if len(defaults)==1 and len(defaults[0])>2 and defaults[0][-1]==link else ''
    route=bool(gateway and gateway in data['Router'][1].split()
               and re.search(r'(?m)^\s*interface:\s*'+re.escape(link)+r'\s*$',path)
               and re.search(r'(?m)^\s*gateway:\s*'+re.escape(gateway)+r'\s*$',path))
    xid=data['Xid'][1]
    carrier='RUNNING' in flags
    usable=(all(v[0]==0 for v in data.values()) and carrier and 'UP' in flags
            and not {'DUPLICATE','TENTATIVE'}.intersection(flags)
            and item[2]=='ok' and ip==data['Yiaddr'][1] and state[0]=='BOUND'
            and all(n.isdigit() for n in state[1:]) and int(state[2])>int(state[3])
            and xid.isdigit() and xid==data['before'][1] and route)
    return dict(begin=t,observed=data,ip=ip,phase=state[0],counts=state[1:],
                obj=item,carrier=carrier,gateway=gateway,route=route,xid=xid,eligible=bool(usable))
def traffic(a,s):
    require(ipaddress.ip_address(s['ip']) in NET,'non-lab source')
    ips={z[4][0] for z in socket.getaddrinfo(NAME,PORT,socket.AF_INET,socket.SOCK_STREAM)}
    require(ips=={a.peer},'lab DNS mismatch')
    nonce=secrets.token_hex(16)
    url='/'+a.run+'/'+nonce
    ctx=ssl.create_default_context(cafile=a.ca)
    with socket.create_connection((a.peer,PORT),3,source_address=(s['ip'],0)) as tcp:
        with ctx.wrap_socket(tcp,server_hostname=NAME) as tls:
            tls.sendall(('GET '+url+' HTTP/1.1\r\nHost: '+NAME+'\r\nConnection: close\r\n\r\n').encode())
            r=http.client.HTTPResponse(tls)
            r.begin()
            body=r.read(128)
            require(r.status==200 and body==nonce.encode(),'unexpected HTTPS payload')
    return nonce
def client(a,log):
    require(sys.platform=='sunos5' and 'OpenIndiana' in Path('/etc/release').read_text(),'OpenIndiana only')
    emit(log,'client',release=Path('/etc/release').read_text(),os=cmd('/usr/bin/uname','-srv'),
         link=a.link,run=a.run,scenario=a.scenario,peer=a.peer)
    end=time.monotonic()+a.seconds
    while time.monotonic()<end:
        s=sample(a.link,a.peer)
        emit(log,'sample',**s)
        if s['eligible']:
            try:
                nonce=traffic(a,s)
                after=sample(a.link,a.peer)
                emit(log,'traffic',nonce=nonce,ip=s['ip'],xid=s['xid'],
                     stable=after['eligible'] and all(after[k]==s[k] for k in ('ip','xid','gateway')),after=after)
            except (OSError,ValueError,http.client.HTTPException) as e:
                emit(log,'error',reason=str(e))
        time.sleep(.5)
    emit(log,'end')
def server(a,log):
    class Receipt(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            match=re.fullmatch('/'+a.run+'/([a-f0-9]{32})',self.path)
            if not match or ipaddress.ip_address(self.client_address[0]) not in NET:
                self.send_error(404)
                return
            body=match[1].encode()
            self.send_response(200)
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            emit(log,'receipt',ip=self.client_address[0],nonce=match[1])
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(a.cert,a.key)
    with http.server.HTTPServer((a.peer,PORT),Receipt) as srv:
        srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
        srv.timeout=1
        emit(log,'server',run=a.run,peer=a.peer,scenario=a.scenario)
        end=time.monotonic()+a.seconds
        while time.monotonic()<end:srv.handle_request()
        emit(log,'end')
def assess(c,s,d):
    head=c[0]
    case=head['scenario']
    require(c[-1]['kind']==s[-1]['kind']==d[-1]['kind']=='end','incomplete time window')
    require([x[0]['kind'] for x in (c,s,d)]==['client','server','dhcp'],'sources')
    for log in (c,s,d):
        require(all(log[0][k]==head[k] for k in ('scenario','run','peer')),'mixed run')
        require(all(a['at']<=b['at'] for a,b in zip(log,log[1:])), 'clock regression')
    require(d[0]['at']<=head['at'] and d[-1]['at']>=c[-1]['at'],'DHCP coverage')
    samples=[x for x in c if x['kind']=='sample']
    require(samples and any(x['observed']['dhcp'][0]==0 for x in samples),'no dhcpagent observations')
    gate={'cold':'up','silent':'up','cached':'up','switch':'switch','overlap':'switch',
          'route-loss':'route_loss','ap-loss':'ap_loss'}[case]
    markers=[x for x in d if x['kind']==gate]
    require(len(markers)==1,'fixture transition')
    t=markers[0]['at']
    before=[x for x in samples if x['at']<t]
    after=[x for x in samples if x['begin']>=t]
    require(before and after and any(x['carrier'] for x in after),'transition not observed')
    if gate=='up':
        require(t-before[0]['begin']>=45 and all(not x['carrier'] for x in before),'need long carrier loss')
        if case in ('cached','silent'):
            require(any(x['phase']=='PRE_BOUND' and x['obj'][2]=='inaccessible' for x in before),'missing PRE_BOUND')
    else:
        require(any(x['eligible'] for x in before),'source never usable')
    if case=='route-loss':
        require(any(x['carrier'] and not x['route'] for x in after),'route loss not sampled')
    if case=='ap-loss':
        require(head['link']=='iwx0' and any(not x['carrier'] for x in after),'need real AP loss')
    requests=[x for x in d if x['kind']=='request' and x['at']>=t]
    acks=[x for x in d if x['kind']=='ack' and x['at']>=t]
    if case=='silent':
        require(requests and not acks and c[-1]['at']-t>=60,'silent period')
        require(not any(x['kind']=='traffic' and x['at']>=t for x in c),'unexpected traffic')
        require(not any(x['eligible'] for x in after),'unexpected lease')
        return 'SILENCE_OBSERVED'
    if case=='overlap':
        require(len({x['server'] for x in d if x['kind']=='ack'})>=2,'two servers required')
    for x in c:
        if x['kind']!='traffic' or not x['stable'] or x['at']<t:continue
        ack=next((v for v in acks if str(v['xid'])==x['xid'] and v['ip']==x['ip'] and v['at']<=x['at']
                  and any(str(q['xid'])==x['xid'] and q['at']<=v['at'] for q in requests)),None)
        if not ack:continue
        if gate!='up' and not any(y['xid']!=x['xid'] and y['eligible'] for y in before):continue
        if case=='overlap' and not any(y['ip']==x['ip'] and y['gateway']==x['after']['gateway'] for y in before):continue
        if any(r['kind']=='receipt' and r['ip']==x['ip'] and r['nonce']==x['nonce'] and t<=r['at']<=x['at'] for r in s):
            return 'NEW_ACK_AND_TRAFFIC'
    raise ValueError('no matching request, ACK, bound address, route and remote HTTPS receipt')
def load(p):
    return [json.loads(z) for z in Path(p).read_text().splitlines()]
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=('client','server','compare'))
    p.add_argument('--isolated',action='store_true')
    p.add_argument('--run')
    p.add_argument('--link',choices=('lab0','iwx0'),default='lab0')
    p.add_argument('--scenario',choices=SCENARIOS)
    p.add_argument('--peer')
    p.add_argument('--seconds',type=int,default=200)
    for key in ('log','ca','key','cert','client','server','dhcp'):p.add_argument('--'+key)
    a=p.parse_args()
    if a.mode=='compare':print(assess(load(a.client),load(a.server),load(a.dhcp)))
    else:
        require(a.isolated and os.geteuid()!=0 and a.scenario and 120<=a.seconds<=900,'isolated unprivileged lab only')
        require(ipaddress.ip_address(a.peer) in NET and re.fullmatch('[a-f0-9]{16}',a.run),'lab configuration')
        with open(a.log,'x') as out:(server if a.mode=='server' else client)(a,out)
