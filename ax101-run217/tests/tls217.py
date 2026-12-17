"""Loopback traffic only. Substitute the illumos route, never the TLS checks."""
import concurrent.futures, os, socket, ssl, struct, subprocess, sys, tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import reach
address='127.0.0.1'
host='probe.invalid'
state={'address':address,'net':['never-tell-the-server','00:11:22:33:44:55','wpa']}
def route(s,ip,port,kind,timeout):
    assert s is state and (port,kind) in [(443,socket.SOCK_STREAM),(53,socket.SOCK_DGRAM)]
    assert ip==address
    p=socket.socket(socket.AF_INET,kind)
    p.settimeout(timeout)
    p.connect(server.getsockname())
    return p

def dns():
    raw,remote=server.recvfrom(1024)
    assert raw[12:]==reach.question(host)
    data=raw[:2]+struct.pack('!HHHHH',0x8180,1,1,0,0)+raw[12:]
    server.sendto(data+struct.pack('!HHHIH',0xc00c,1,1,60,4)+socket.inet_aton('192.0.2.9'),remote)

def respond(code,negative):
    cli,peer=server.accept()
    cli.settimeout(4)
    with cli:
        try:
            tls=ctx.wrap_socket(cli,server_side=True)
        except ssl.SSLError:
            if negative:
                return
            raise
        with tls:
            assert not negative
            got=b''
            while b'\r\n\r\n' not in got:
                part=tls.recv(1024)
                assert part and len(got)<512
                got+=part
            assert got==b'GET /generate_204 HTTP/1.1\r\nHost: probe.invalid\r\nConnection: close\r\n\r\n'
            tls.sendall(('HTTP/1.1 %d Test\r\nLocation: https://ignored.invalid/\r\nContent-Length: 0\r\n\r\n'%code).encode())
with tempfile.TemporaryDirectory() as td,concurrent.futures.ThreadPoolExecutor(1) as pool,patch.object(reach,'connect',route):
    cert=Path(td)/'cert.pem'
    key=Path(td)/'key.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-keyout',key,'-out',cert,'-days','1',
        '-nodes','-subj','/CN='+host,'-addext','subjectAltName=DNS:'+host],check=True,stderr=subprocess.PIPE)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert,key)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as server:
        server.settimeout(5)
        server.bind((address,0))
        job=pool.submit(dns)
        assert reach.resolve(state,host,[address])=='192.0.2.9'
        job.result()
    with socket.socket() as server:
        server.settimeout(5)
        server.bind((address,0))
        server.listen(1)
        for trust,name,code,wanted in [(False,host,204,None),(True,'wrong.invalid',204,None),
                (True,host,204,'internet'),(True,host,302,'portal_possible'),
                (True,host,200,'portal_possible'),(True,host,503,'unknown')]:
            job=pool.submit(respond,code,wanted is None)
            with patch.dict(os.environ,{'SSL_CERT_FILE':str(cert) if trust else '/dev/null'}):
                try:
                    result=reach.secure(state,name,address)
                except ssl.SSLCertVerificationError:
                    result=None
                assert result==wanted
            job.result()
print('LOOPBACK=PASS UDP DNS, TLS real 204/302/200/503, wrong host, untrusted certificate, exact outbound request')
