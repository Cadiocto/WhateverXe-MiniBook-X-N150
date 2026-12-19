"""RC4 review. Whole reach.check with real UDP DNS, TLS and plain captive page.
All sockets terminate on loopback. Substitute only transport destination, OS
interface observations, and deterministic getaddrinfo data for .invalid.
"""
from pathlib import Path
import concurrent.futures, os, socket, ssl, struct, subprocess, sys, tempfile, threading
from unittest.mock import patch
src=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(src/'tests'),str(src/'app')]
from test_rc2 import live
from fixtures import A,D
import reach
if not __debug__:
    raise SystemExit('requires assertions')
local='127.0.0.1'
a,b,w='first.invalid','second.invalid','ordinary.invalid'
w2='backup.invalid'
public='93.184.216.34'
ns='192.0.2.1'
lease='192.0.2.2'
def command(args,timeout):
    if args[0]==sys.executable:
        assert args[1:3]==['-ISB','-c'] and 'getaddrinfo' in args[3]
        assert args[4] in (w,w2,a,b) and timeout==3
        return (1,'') if case=='nss' else (0,public)
    if args[0]=='/usr/sbin/arp':
        assert args[1:]==['-an']
        return 0,'iwx0 192.0.2.1 incomplete' if case=='gateway' else ''
    assert args[:3]==['/usr/sbin/route','-n','get'] and args[3] in (ns,lease,public,'192.168.11.1')
    return 0,' interface: '+('tun0' if case=='vpn' and args[3]==public else 'iwx0')
def dns(sock,ip):
    msg,peer=sock.recvfrom(1024)
    q=msg[12:]
    host,=[n for n in (a,b,w,w2) if q==reach.question(n)]
    seen.append((ip,host))
    header=struct.pack('!HHHHH',0x8180,1,1,0,0)
    if case in ('lease','gateway') and ip==ns:
        header=struct.pack('!HHHHH',0x8183,1,0,0,0)
        sock.sendto(msg[:2]+header+q,peer)
    else:
        dst='192.168.11.1' if case=='portal' else public
        sock.sendto(msg[:2]+header+q+struct.pack('!HHHIH',0xc00c,1,1,30,4)+socket.inet_aton(dst),peer)
def http(server,port):
    peer,_=server.accept()
    with peer:
        peer.settimeout(4)
        try:
            stream=tls.wrap_socket(peer,server_side=True) if port==443 else peer
        except ssl.SSLError:
            if case!='trust':
                raise
            return
        with stream:
            message=b''
            while b'\r\n\r\n' not in message:
                chunk=stream.recv(2048)
                assert chunk and len(message)<2048
                message+=chunk
            host=message.split(b'Host: ')[1].split(b'\r')[0].decode()
            assert host in (a,b,w,w2)
            path='/' if host in (w,w2) else '/generate_204'
            assert message==f'GET {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n'.encode()
            seen.append((port,host))
            if port==80:
                assert case=='portal'
                line='302 Found\r\nLocation: /login'
            elif host in (w,w2):
                line='503 Unavailable' if case=='web' or (case=='backup' and host==w) or (case=='single' and host==w2) else '200 OK'
                if case=='malformed':
                    line='200x Invalid'
                if case=='web_redirect':
                    line='302 Found\r\nLocation: https://untrusted.invalid/'
            else:
                line='503 Unavailable' if case in ('both','single') or case=='one' and host==b or case=='reverse' and host==a else '204 No Content'
            body=b'page' if line=='200 OK' else b''
            stream.sendall(f'HTTP/1.1 {line}\r\nContent-Length: {len(body)}\r\n\r\n'.encode()+body)
def transport(s,ip,port,kind,timeout):
    assert (port,ip) in ((53,ns),(53,lease),(80,'192.168.11.1'),(443,public))
    assert kind==(socket.SOCK_DGRAM if port==53 else socket.SOCK_STREAM)
    server=servers[port]
    jobs.append(pool.submit(dns,server,ip) if port==53 else pool.submit(http,server,port))
    client=socket.socket(socket.AF_INET,kind)
    client.settimeout(timeout)
    client.connect(server.getsockname())
    return client

with patch.object(reach,'WEB','localhost'):
    assert reach.system('localhost')==local
print('LOCAL_NSS_CHILD=PASS')
def resources():
    return len(os.listdir('/proc/self/fd')),threading.active_count()
before=resources()
with tempfile.TemporaryDirectory() as td, concurrent.futures.ThreadPoolExecutor(4) as pool:
    root=Path(td)
    cert,key=root/'test.crt',root/'test.key'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-keyout',key,'-out',cert,
        '-days','1','-nodes','-subj','/CN='+a,'-addext','subjectAltName=DNS:'+a+',DNS:'+b+',DNS:'+w+',DNS:'+w2],
        check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(cert,key)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as ds, socket.socket() as ht, socket.socket() as st:
        servers={53:ds,80:ht,443:st}
        for port,server in servers.items():
            server.settimeout(4)
            server.bind((local,0))
            if port!=53:
                server.listen(4)
        with patch.object(reach,'HOSTS',(a,b)),patch.object(reach,'WEB',w),patch.object(reach,'BACKUP',w2),patch.object(reach.sys,'platform','sunos5'), \
             patch.object(reach,'servers',return_value=[ns]),patch.object(reach,'command',command),patch.object(reach,'connect',transport):
            for case,expected in [('ok','internet'),('one','internet'),('web','partial'),('nss','dns_down'),
                     ('vpn','other_route'),('trust','tls_error'),('lease','dns_down'),
                     ('backup','internet'),('both','internet'),('reverse','internet'),
                     ('single','partial'),('malformed','unknown'),('web_redirect','partial'),
                     ('gateway','gateway_down'),('portal','portal'),('ok','internet')]:
                seen,jobs=[],[]
                s=live(D if case=='portal' else A,port_valid=True,dns_match=False,lease_dns=[lease])
                with patch.dict(os.environ,{'SSL_CERT_FILE':str(cert) if case!='trust' else '/dev/null'}):
                    result=reach.check(s)
                for j in jobs:
                    j.result()
                assert result['probe']==expected,(case,result,seen)
                if case=='ok':
                    assert result['web_ok']==result['nss_ok']==1 and result['service_ok']==2
                    assert seen==[(ns,a),(443,a),(ns,b),(443,b),(ns,w),(443,w)],seen
                if case=='both':
                    assert result['web_ok']==2 and result['service_ok']==0
                    assert result['first_http']==result['last_http']==503
                if case=='backup':
                    assert result['primary_web_http']==503 and result['backup_web_http']==200
                if case=='lease':
                    assert result['lease_dns_ok'] is True and (lease,a) in seen
                if case=='portal':
                    assert (80,a) in seen and (80,b) in seen
                print('PATH',case,expected,'PASS',len(jobs))
after=resources()
assert before==after,(before,after)
print('RC4_LOOPBACK=PASS',before,after)
