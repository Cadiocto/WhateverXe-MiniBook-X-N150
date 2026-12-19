"""Loopback only. Real TLS with trust and host checks. Synthetic illumos and DNS observations."""
import argparse, concurrent.futures, os, socket, ssl, subprocess, sys, tempfile, unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
args=argparse.ArgumentParser()
args.add_argument('source',type=Path)
args.add_argument('--app',type=Path)
opt=args.parse_args()
root=opt.source.resolve()
app=opt.app.resolve() if opt.app else root/'app'
sys.path[:0]=[str(app),str(root/'tests')]
import reach,axio
from test_rc5 import A,port
assert Path(reach.__file__).resolve().parent==app
print('under_test',axio.V,flush=True)
sites=('a.invalid','b.invalid','web.invalid','alt.invalid')
ok204=b'HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n'
ok200=b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 4\r\n\r\npass'
no=b'HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\n\r\n'
line=b'HTTP/1.1 200 OK\r\n'
incomplete=b'HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n'
class LocalWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d=tempfile.TemporaryDirectory()
        cls.addClassCleanup(d.cleanup)
        crt,key=Path(d.name)/'c.pem',Path(d.name)/'k.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-keyout',key,'-out',crt,
                        '-days','1','-nodes','-subj','/CN='+sites[0],'-addext',
                        'subjectAltName='+','.join('DNS:'+name for name in sites)],
                       stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
        cls.tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        cls.tls.load_cert_chain(crt,key)
        cls.cert=str(crt)
    def measure(self,codes):
        exchanges=[]
        jobs=[]
        def serve():
            peer,_=server.accept()
            peer.settimeout(4)
            with self.tls.wrap_socket(peer,server_side=True) as channel:
                msg=b''
                while b'\r\n\r\n' not in msg:
                    part=channel.recv(2048)
                    assert part and len(msg)<4096
                    msg+=part
                name=msg.split(b'Host: ')[1].split(b'\r\n')[0].decode('ascii')
                i=sites.index(name)
                path='/generate_204' if i<2 else '/'
                assert msg.startswith(('GET '+path+' HTTP/1.1\r\n').encode())
                exchanges.append(i)
                wire=codes[i]
                if isinstance(wire,tuple):
                    for packet in wire:
                        channel.sendall(packet)
                else:
                    channel.sendall(wire)
        def local(s,ip,portnum,kind,timeout):
            assert ip=='93.184.216.34' and portnum==443 and kind==socket.SOCK_STREAM
            jobs.append(pool.submit(serve))
            return socket.create_connection(server.getsockname(),timeout)
        with ExitStack() as stack:
            pool=stack.enter_context(concurrent.futures.ThreadPoolExecutor(4))
            server=stack.enter_context(socket.socket(socket.AF_INET,socket.SOCK_STREAM))
            server.bind(('127.0.0.1',0))
            server.listen(4)
            server.settimeout(4)
            stack.enter_context(patch.dict(os.environ,{'SSL_CERT_FILE':self.cert}))
            for name,value in dict(HOSTS=sites[:2],WEB=sites[2],BACKUP=sites[3],
                     sys=SimpleNamespace(platform='sunos5',executable=sys.executable),
                     servers=lambda:['192.0.2.1'],packets=lambda:{},route=lambda ip:'iwx',
                     neighbour=lambda *args:'resolved',system=lambda host:'93.184.216.34',
                     resolve=lambda *args:'93.184.216.34',connect=local).items():
                stack.enter_context(patch.object(reach,name,value))
            verdict=reach.check(port(A,25))
            for job in jobs:
                job.result()
        print('requests',exchanges,'probe',verdict.get('probe'),'service_ok',verdict.get('service_ok'),
              'web_ok',verdict.get('web_ok'),'primary',verdict.get('primary_web'),
              'backup',verdict.get('backup_web'),flush=True)
        self.assertIn(2,exchanges)
        return verdict['probe']
    def test_control_mixed_with_page(self):
        self.assertEqual(self.measure((ok204,no,ok200,no)),'internet')
    def test_control_both_services_down(self):
        self.assertEqual(self.measure((no,no,ok200,ok200)),'internet')
    def test_control_204_alone(self):
        self.assertNotEqual(self.measure((ok204,ok204,no,no)),'internet')
    def test_control_complete_in_pieces(self):
        self.assertEqual(self.measure((ok204,no,(ok200[:12],ok200[12:]),no)),'internet')
    def test_control_secondary_valid(self):
        self.assertEqual(self.measure((no,ok204,no,ok200)),'internet')
    def test_TL51_ordinary_line_only(self):
        self.assertNotEqual(self.measure((ok204,no,line,line)),'internet')
    def test_TL51_two_empty_web_responses(self):
        self.assertNotEqual(self.measure((no,no,line,line)),'internet')
    def test_TL51_promised_payload_never_starts(self):
        self.assertNotEqual(self.measure((ok204,ok204,incomplete,incomplete)),'internet')
    def test_TL51_control_line_only(self):
        self.assertNotEqual(self.measure((b'HTTP/1.1 204 No Content\r\n',no,ok200,no)),'internet')
if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
