import unittest,hashlib
from identity9 import answer,PACKAGES,manifests,TARGETS,signature


def sample(missing=None):
    rows=[]
    for n in PACKAGES:
        if n==missing:
            rows.append('absent')
            rows.append(n+' rc=1')
        else:
            rows.append('pkg://openindiana.org/'+n+'@0.5.11-2026.0.0.23344:20261030T181133Z i--')
            rows.append(n+' rc=0')
    return '\n'.join(rows)


class Identity(unittest.TestCase):
    def test_partial(self):
        for k in PACKAGES:
            r=answer(sample(k))
            self.assertFalse(r['four_complete'])
            self.assertNotIn(k,r['versions'])
            self.assertEqual(r['runtime_abi'],'UNVERIFIED')
        r=answer(sample())
        self.assertTrue(r['four_complete'] and r['same_incorporation'])
        self.assertFalse(r['mixed_branches'])
        self.assertTrue(answer(sample().replace('23344','23356',1))['mixed_branches'])

    def test_missing_and_duplicate(self):
        s=sample()
        for bad in (s+'\n'+s,s.replace('rc=0','rc=1',1),s.split('\n',1)[1],
                    s.replace('openindiana.org','other'),s+'\nunknown',s.rsplit('\n',1)[0]):
            with self.assertRaises(ValueError):
                answer(bad)

    def test_manifest(self):
        path='usr/include/sys/param.h'
        self.assertEqual(len(TARGETS),17)
        line='file '+hashlib.sha1(b'ABC').hexdigest()+' path='+path+' pkg.content-hash=file:sha256:'+(
            hashlib.sha256(b'ABC').hexdigest())+' pkg.content-hash=gzip:sha256:'+'1'*64
        for data in (b'ABC',b'BCD'):
            m=manifests(line+'\nfile ignored path=elsewhere',TARGETS,lambda n:data)
            self.assertEqual(m[path]['content_checked'],{'sha1':data==b'ABC','sha256':data==b'ABC'})
        self.assertEqual(manifests('',TARGETS,lambda n:None),{})
        self.assertEqual(signature(b'a /* b */')['noncomment'],signature(b'a')['noncomment'])
