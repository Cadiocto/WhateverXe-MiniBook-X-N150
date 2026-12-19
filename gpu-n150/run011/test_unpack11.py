import hashlib,io,tarfile,tempfile,unittest
from pathlib import Path
from unpack11 import TARGET,regular_files


def trial(dest,rows,expected='file',original=b'review'):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode='w:xz') as t:
        for name,kind in rows:
            member=tarfile.TarInfo(name)
            member.type=kind
            member.size=6
            member.mode=0o755
            t.addfile(member,io.BytesIO(b'review'))
    sample=dict(bytes=6,sha256=hashlib.sha256(original).hexdigest(),
                path=str(TARGET/expected),mode='0o755')
    b.seek(0)
    regular_files(b,dict(files={expected:sample}),dest)


class ReviewTree(unittest.TestCase):
    def test_inert(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'profile'
            trial(root,[('file',tarfile.REGTYPE)])
            self.assertEqual((root/'file').stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):trial(root,[('file',tarfile.REGTYPE)])

    def test_refusals(self):
        f=('file',tarfile.REGTYPE)
        for entries,k,ref in [([f,f],'file',b'review'),([],'file',b'review'),
                ([('file',tarfile.SYMTYPE)],'file',b'review'),
                ([('../escape',tarfile.REGTYPE)],'../escape',b'review'),
                ([f],'other',b'review'),([f],'file',b'changed')]:
            with tempfile.TemporaryDirectory() as d,self.assertRaises(ValueError):
                trial(Path(d)/'profile',entries,k,ref)
