"""Independent data read after a rollback. Real Manager and Watch threads and TLS."""
from contextlib import ExitStack
from pathlib import Path
import concurrent.futures,os,socket,ssl,subprocess,tempfile,threading,sys
from unittest.mock import patch
from fixtures import A,B,C
from test_rc5 import Bench
import reach

assert __debug__ and sys.platform=='linux'
names=('a.invalid','b.invalid','web.invalid','alt.invalid')
ip='93.184.216.34'
with tempfile.TemporaryDirectory() as td,ExitStack() as stack:
    root=Path(td)
    cert=root/'c.pem'
    key=root/'k.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-keyout',key,'-out',cert,
        '-days','1','-nodes','-subj','/CN='+names[0],'-addext',
        'subjectAltName='+','.join('DNS:'+name for name in names)],check=True,stderr=subprocess.PIPE)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert,key)
    server=stack.enter_context(socket.socket())
    server.bind(('127.0.0.1',0))
    server.listen(4)
    server.settimeout(4)
    pool=stack.enter_context(concurrent.futures.ThreadPoolExecutor(4))
    stack.enter_context(patch.dict(os.environ,{'SSL_CERT_FILE':str(cert)}))
    def serve():
        with server.accept()[0] as raw,ctx.wrap_socket(raw,server_side=True) as channel:
            channel.settimeout(3)
            msg=b''
            while b'\r\n\r\n' not in msg:
                block=channel.recv(2048)
                assert block and len(msg)<2048
                msg+=block
            name=msg.split(b'Host: ')[1].split(b'\r')[0].decode('ascii')
            i=names.index(name)
            assert msg.startswith(b'GET /generate_204 ' if i<2 else b'GET / HTTP')
            requests.append(i)
            response=[b'204 No Content\r\n\r\n',b'503 Unavailable\r\n\r\n',
                      b'200 OK\r\nContent-Length: 4\r\n\r\n',
                      b'200 OK\r\nTransfer-Encoding: chunked\r\n\r\n4\r\n'][i]
            if i==3 and working:
                response+=b'pass\r\n0\r\n\r\n'
            channel.sendall(b'HTTP/1.1 '+response)
    def connect(state,addr,port,kind,timeout):
        assert addr==ip and port==443 and kind==socket.SOCK_STREAM
        assert state['net']==A and state['ack_match'] and state['port_valid']
        assert b.steps==['drop','cache','start','ACK']
        jobs.append(pool.submit(serve))
        return socket.create_connection(server.getsockname(),timeout)

    # Replace the transport destination and platform observations only.
    for k,v in dict(HOSTS=names[:2],WEB=names[2],BACKUP=names[3],
            sys=type('Platform',(),dict(platform='sunos5',executable=sys.executable)),
            connect=connect,servers=lambda:['192.0.2.9'],packets=lambda:{},
            system=lambda host:ip,route=lambda addr:'iwx',
            neighbour=lambda *args:'resolved',resolve=lambda *args:ip).items():
        stack.enter_context(patch.object(reach,k,v))
    for target in (B,C):
        for working in (True,False):
            b=Bench(root/('B' if target==B else 'C')/str(working))
            m=b.c
            m.prefs.update(auto=working,external=True,refresh=False,switch=False)
            b.delay=.8
            observed=[]
            done=threading.Event()
            jobs,requests=[],[]
            def changed(action,**kw):
                result=b.call(action,**kw)
                if action=='drain':
                    b.s['route_id']='new-route-snapshot'
                return result
            def notice(g,k,s,extra):
                if k=='source_restored':
                    assert extra['internet']=='checking'
                if extra['probe_details']:
                    observed.append(extra)
                    done.set()
            m.call=changed
            m.notify=notice
            m.submit('join',target)
            m.thread.start()
            try:
                assert done.wait(8),(b.steps,b.logs[-2:])
            finally:
                m.close()
                m.thread.join(6)
            assert not m.thread.is_alive()
            for job in jobs:job.result()
            assert requests==[0,1,2,3],requests
            verdict=observed[0]['probe_details']
            assert verdict['primary_web_error']=='bad_http'
            assert verdict['service_ok']==1 and verdict['web_ok']==int(working)
            assert (verdict['probe']=='internet')==working
            assert b.steps==['drop','cache','start','ACK'] and b.s['net']==A
            assert not m.blocked and not m.prefs['switch']
            print('RESTORED_TLS',target==B,'web_expected',working,'probe',verdict['probe'],'reads',requests)
    print('POSTDROP_TLS=PASS 4 verified exchanges with fresh address after rejection')
