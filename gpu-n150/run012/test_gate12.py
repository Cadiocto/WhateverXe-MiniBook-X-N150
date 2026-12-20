import io, contextlib
import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
import gate12 as g


class Seal(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.e=Path(tmp.name)
        for k,b in {'proto.sha256':g.PROTO,'objects.sha256':b'','sdk.sha256':b'nonempty',
                    'collect.exit':b'0\n','inventory.json':b'{"v":1}'}.items():
            (self.e/k).write_bytes(b)

    def verify(self):
        log=io.StringIO()
        with contextlib.redirect_stdout(log):
            result=g.gate('R12-K01',self.e,self.e,lambda _:dict(v=1))
        self.assertIn('Final inventory checks',log.getvalue())
        return result

    def test_pinned_only(self):
        self.assertTrue(self.verify())
        self.assertEqual((self.e/'inspected12.json').read_bytes(),b'{"v":1}')

    def test_proto_changes(self):
        for value in (b'',b'0'+g.PROTO[1:],g.PROTO*2,g.PROTO+g.PROTO.replace(b'.gitignore',b'module')):
            with self.subTest(value=value):
                (self.e/'proto.sha256').write_bytes(value)
                self.assertFalse(self.verify())
                self.assertTrue(json.loads((self.e/'gate12.json').read_text())['equal'])

    def test_products(self):
        (self.e/'objects.sha256').write_bytes(b'x.o\n')
        self.assertFalse(self.verify())

    def test_compare_independently(self):
        for raw in (b'{"v":0}',b'{"v":true}',b'{"v":0,"v":1}',b''):
            (self.e/'inventory.json').write_bytes(raw)
            self.assertFalse(self.verify())
            self.assertEqual((self.e/'inspected12.json').read_bytes(),raw)
        (self.e/'inventory.json').unlink()
        self.assertFalse(self.verify())
