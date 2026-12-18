import io
import tempfile
from pathlib import Path
import unittest
from port import edit


class Anchor(unittest.TestCase):
    def test_exact_or_reject(self):
        with tempfile.TemporaryDirectory() as work:
            p = Path(work)/'fixture'
            p.write_text('a\nb\n')
            log = io.StringIO()
            for before in ('c','\n'):
                with self.assertRaises(ValueError):
                    edit(p,[('a','d'),(before,'e')],log)
                self.assertEqual(p.read_text(),'a\nb\n')
            edit(p,[('a','d')],log)
            self.assertEqual(p.read_text(),'d\nb\n')
            self.assertIn('+d',log.getvalue())

    def test_only_identical_fallback(self):
        import hashlib
        import subprocess as sp
        from inputs import acquire
        url='https://dri.freedesktop.org/libdrm/libdrm-2.4.134.tar.xz'
        digest=hashlib.sha256(b'sample').hexdigest()
        def get(args):
            if args[-1]==url:
                raise sp.CalledProcessError(28,args)
            return b'sample'
        history=[]
        self.assertEqual(acquire(url,digest,history,get),b'sample')
        self.assertEqual(history[0],dict(url=url,error=28))
        self.assertEqual(history[1]['sha256'],digest)
        with self.assertRaises(ValueError):
            acquire(url,digest,[],lambda _:b'changed')
