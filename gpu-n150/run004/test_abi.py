"""Positive fixtures are synthesized from A1, never owner results."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import abi as a


class TestTarget(unittest.TestCase):
    def setUp(self):
        self.b=json.loads(a.BASELINE.read_text())
        self.d=dict(format=1, script=a.collector.sha(Path(a.collector.__file__).read_bytes()),
                    active_be=['test'],kernel=['SunOS','5.11','c893fd03ad-dirty','i86pc'],
                    status='TARGET RUNTIME ABI UNVERIFIED',loaded=list(a.SYSTEM),tools={},boot_time=[2])
        self.f={a.collector.ROTFB:dict(sha256=a.ROTFB)}
        self.d['files']=self.f
        for k,v in self.b['headers'].items():
            self.f['usr/include/'+k]=dict(sha256=v)
        for k in a.collector.PROVIDERS:
            self.f[k]=dict(error='FileNotFoundError')
        for k in a.collector.PROVIDERS[:4]:
            p=Path(k).name
            self.f[k]=dict(sha256=self.b['hashes'][p],mtime=1,elf64le_machine=62,
                           symbols=[[n,*t,True] for n,t in self.b['providers'][p].items()])
        self.gen=self.f[a.collector.PROVIDERS[1]]
        self.gen['layout']=json.loads(json.dumps(self.b['layout']))

    def result(self):
        r=a.compare(self.b,self.d)
        self.assertIn('UNVERIFIED',r['runtime'])
        self.assertEqual('NOT APPROVED',r['installation'])
        return r['unconfirmed']

    def test_equal_is_not_runtime(self):
        self.assertEqual(self.result(),[])
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'fixture.zip'
            a.collector.write_report(self.d,p)
            self.assertEqual(a.read_private(p),self.d)
            with zipfile.ZipFile(p,'a') as z:
                z.writestr('../forbidden','x')
            with self.assertRaises(ValueError):
                a.read_private(p)

    def test_no_lkpi(self):
        self.b['modules']['headless']['deps'].remove('linuxkpi')
        self.assertIn('function.headless.alloc_pages',self.result())

    def test_wrong_kind(self):
        for row in self.f[a.collector.PROVIDERS[2]]['symbols']:
            if row[0]=='specfind':
                row[1]=1
        self.assertIn('function.drm_core.specfind',self.result())

    def test_ambiguous(self):
        self.f[a.collector.PROVIDERS[4]]=self.f[a.collector.PROVIDERS[3]]
        self.assertIn('gfx_private.one',self.result())

    def test_visibility(self):
        self.f[a.collector.PROVIDERS[2]]['symbols'][0][3]=2
        self.assertTrue(any(x.startswith('route.drm_core.') for x in self.result()))

    def test_changed_after_boot(self):
        self.gen['mtime']=3
        self.assertIn('genunix.boot',self.result())

    def test_unknown_be(self):
        self.d['active_be']=[]
        self.assertIn('BE',self.result())

    def test_layout(self):
        self.gen['layout']['dev_ops']['bits']['devo_rev']+=8
        self.assertIn('CTF.dev_ops',self.result())

    def test_symbol_collision(self):
        self.gen['symbols'].append(['alloc_pages',2,1,0,169,True])
        self.assertNotIn('function.display.alloc_pages',self.result())
        self.b['modules']['display']['deps'].remove('linuxkpi')
        self.assertIn('route.display.alloc_pages',self.result())


if __name__=='__main__':
    unittest.main()
