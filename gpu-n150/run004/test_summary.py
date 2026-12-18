"""Synthetic negative controls for the owner comparison. No access to owner files."""
import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile

import abi
import owner_summary as report
import test_abi


class Summary(unittest.TestCase):
    def setUp(self):
        fixture=test_abi.TestTarget()
        fixture.setUp()
        self.d=fixture.d
        self.f=self.d['files']
        self.paths=abi.collector.PROVIDERS
        for i,k in enumerate(self.paths[:4]):
            self.f[k]['type']=2 if i==0 else 1

    def test_digest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.zip'
            abi.collector.write_report(self.d,p)
            h=hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertEqual(self.d,report.verify_owner(p,h))
            with self.assertRaisesRegex(ValueError,'private transport'):
                report.verify_owner(p,'0'*64)

    def test_false_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.zip'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('REPORT.txt','ok')
                z.writestr('abi.json','{}')
                z.writestr('SHA256SUMS.txt','a  REPORT.txt\nb  abi.json\n')
            with self.assertRaisesRegex(ValueError,'digest'):
                report.verify_owner(p,hashlib.sha256(p.read_bytes()).hexdigest())

    def test_false_reader(self):
        self.d['script']='changed'
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.zip'
            abi.collector.write_report(self.d,p)
            with self.assertRaisesRegex(ValueError,'reader version'):
                report.verify_owner(p,hashlib.sha256(p.read_bytes()).hexdigest())

    def test_shadow(self):
        self.f[self.paths[5]]=self.f[self.paths[3]]
        with self.assertRaisesRegex(ValueError,'ambiguous or missing'):
            report.system(self.d)

    def test_type(self):
        self.f[self.paths[0]]['type']=1
        with self.assertRaisesRegex(ValueError,'machine'):
            report.system(self.d)

    def test_same_name_different_type(self):
        self.f[self.paths[2]]['symbols'].append(['specfind',1,1,0,323,True])
        with self.assertRaisesRegex(ValueError,'nonunique'):
            report.system(self.d)

    def test_visibility(self):
        f=self.f[self.paths[2]]
        f['symbols']+=[['undefined',2,1,0,3,False],['hidden',2,1,2,3,True]]
        _,entries=report.system(self.d)
        self.assertNotIn('hidden',entries['specfs'])
        self.assertNotIn('undefined',entries['specfs'])
        self.assertEqual(entries['specfs']['specfind'][0],2)

    def test_layout_strict(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'gfx_private-ctf.txt'
            p.write_text('  [3] struct proc (10 bytes)\n\tp_id type=19 off=8 bits\n')
            v=dict(layout={'proc':dict(bytes=10,bits=dict(p_id=8))})
            self.assertTrue(report.ctf(p.parent,'gfx_private',v)['complete'])
            v['layout']['proc']['bits']['extra']=8
            self.assertFalse(report.ctf(p.parent,'gfx_private',v)['complete'])
            self.assertFalse(report.ctf(p.parent,'gfx_private',dict(ctf_error='unsupported'))['complete'])
            p.write_text('')
            self.assertFalse(report.ctf(p.parent,'gfx_private',{})['complete'])


if __name__=='__main__':
    unittest.main()
