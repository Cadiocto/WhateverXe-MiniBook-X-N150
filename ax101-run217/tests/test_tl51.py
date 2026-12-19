"""TL51. Real verified TLS, synthetic resolver and local peer. No radio."""
import concurrent.futures, os, socket, ssl, subprocess, tempfile, time, threading, unittest
from pathlib import Path
from unittest.mock import patch
from fixtures import A
import reach

PAGE=b'HTTP/1.1 200 OK\r\n'
BODY=PAGE+b'Content-Length: 4\r\n\r\n'
CHUNK=PAGE+b'Transfer-Encoding: chunked\r\n\r\n'
CTL=b'HTTP/1.1 204 No Content\r\n\r\n'

class Stream(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        crt=Path(temp.name)/'loop.crt'
        key=Path(temp.name)/'loop.key'
        cls.host='ordinary.invalid'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-keyout',key,'-out',crt,
                        '-days','1','-nodes','-subj','/CN='+cls.host,
                        '-addext','subjectAltName=DNS:'+cls.host],
                       stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
        cls.tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        cls.tls.load_cert_chain(crt,key)
        cls.cert=str(crt)

    def wire(self,*items,page=True,budget=2):
        event=threading.Event()
        s=dict(_detail={},_slot='sample',_cancel=event,net=A)
        def local(*args):
            return socket.create_connection(server.getsockname(),2)
        def peer():
            with server.accept()[0] as raw,self.tls.wrap_socket(raw,server_side=True) as channel:
                channel.settimeout(3)
                message=b''
                while b'\r\n\r\n' not in message:
                    part=channel.recv(1024)
                    assert part and len(message)<512
                    message+=part
                self.assertEqual(len(message.splitlines()),4)
                for data in items:
                    if data is event or data=='cancel':
                        event.set()
                    elif isinstance(data,float):
                        time.sleep(data)
                    else:
                        channel.sendall(data)
        with socket.socket() as server, concurrent.futures.ThreadPoolExecutor(1) as pool:
            server.settimeout(3)
            server.bind(('127.0.0.1',0))
            server.listen(1)
            job=pool.submit(peer)
            with patch.dict(os.environ,{'SSL_CERT_FILE':self.cert}),patch.object(reach,'connect',local), \
                 patch.object(reach,'WEB',self.host if page else 'other.invalid'):
                s['_end']=time.monotonic()+budget
                def run():
                    return reach.secure(s,self.host,'93.184.216.34')
                result=reach.outcome(s,self.host,run)
            job.result()
        self.assertNotIn('secret',str(s['_detail']))
        return result

    def test_fragmented_header_and_body(self):
        self.assertEqual(self.wire(BODY[:8],.01,BODY[8:-1],.01,b'\n',.01,b'pass'),'internet')
        self.assertEqual(self.wire(PAGE+b'Connection: close\r\n\r\nsecret'),'internet')

    def test_empty_and_malformed(self):
        for bad in [PAGE,PAGE+b'\r\n',PAGE+b'Content-Length: 0\r\n\r\n',BODY,
                    PAGE+b'X: a\x00b\r\n\r\nsecret',PAGE+b'NoColon\r\n\r\nsecret',
                    PAGE+b'Content-Length: -1\r\n\r\nsecret',PAGE+b' A: b\r\n\r\nsecret',
                    PAGE+b'Content-Length: 2\r\nContent-Length: 5\r\n\r\nsecret',
                    PAGE+b'Content-Length: 4\r\nTransfer-Encoding: chunked\r\n\r\n4\r\npass',
                    PAGE+b'X: '+b'k'*16400+b'\r\n\r\nsecret']:
            with self.subTest(length=len(bad)):
                self.assertEqual(self.wire(bad),'unknown')

    def test_chunk_framing(self):
        self.assertEqual(self.wire(CHUNK,b'4;x="text"\r',.01,b'\n',.01,b'pass\r\n0\r\n\r\n'),'internet')
        for bad in (b'0\r\n\r\n',b'4\r\n',b'4',b'Z\r\nsecret',b'4;\r\nsecret',b'-1\r\nsecret'):
            self.assertEqual(self.wire(CHUNK+bad),'unknown')

    def test_control_without_body(self):
        self.assertEqual(self.wire(CTL,page=False),'internet')
        self.assertEqual(self.wire(CTL[:-2],page=False),'unknown')
        self.assertEqual(self.wire(CTL[:-2]+b'Content-Length: 3\r\n\r\n',page=False),'unknown')

    def test_deadline_and_cancel(self):
        self.assertEqual(self.wire(BODY,.42,budget=.2),'timeout')
        self.assertEqual(self.wire(BODY,.03,'cancel',.32),'cancelled')

if __name__=='__main__':
    unittest.main(verbosity=2)
