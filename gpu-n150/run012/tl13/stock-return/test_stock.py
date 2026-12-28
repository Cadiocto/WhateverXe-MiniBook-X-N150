# SPDX-License-Identifier: MIT
"""All observations are synthetic. The test never opens hardware or needs root."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import io
import os
import subprocess as sp
import sys
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tl11/recovery/preflight')]
import stock as s

ROOT = 'privatepool/ROOT/HipsterA'
GUID = '18446744073709551123'
STAMP = 1800000001
MOD = ['Id Loadaddr Size Info Rev Module Name',
       '0 ffffffff80000000 42887 - 0 unix (SunOS)',
       '1 ffffffff80200000 73637 - 0 genunix (Generic)',
       '122 fffffffff000ba50 801c 85 1 vgatext (text)',
       '123 fffffffff000bb50 801c 85 1 iwx (wireless)']
NAME = 'OI-N150-STOCK-RETURN-RU.zip'


class Stock(unittest.TestCase):
    def setUp(self):
        self.lines = []
        self.table = MOD[:]
        self.zone = ['global']
        self.hint = []
        self.be = ['HipsterA;guid;NR;/;123;static;555']
        self.stamp = STAMP
        self.guid = [GUID]
        self.boot = [ROOT]
        self.mounts = [ROOT+' / zfs rw 0', 'privatepool/home /export/home zfs rw 0']
        self.kernel = SimpleNamespace(machine='i86pc', version='illumos-c893fd03ad-dirty')
        for k, item in [
            ('kernel_stub', patch.object(s.os,'uname',return_value=self.kernel)),
            ('sys_stub', patch.object(s.sys,'platform','sunos5')),
            ('uid',patch.object(s.os,'getuid',return_value=100)),
            ('euid',patch.object(s.os,'geteuid',return_value=100)),
            ('runner',patch.object(s.c,'run',side_effect=self.command)),
            ('say',patch.object(s.c,'say',side_effect=self.lines.append)),
            ('mount',patch.object(s.c,'read_mounts',side_effect=lambda:self.mounts)),
            ('digest',patch.object(s.c,'digest',side_effect=lambda path:s.c.BASELINE.get(
                path,s.probe.ROTFB12))),
            ('cfg',patch.object(s,'overrides',return_value=('нет файла',None)))]:
            setattr(self,k,item.start())
            self.addCleanup(item.stop)

    def command(self,args):
        return {('/usr/bin/zonename',):self.zone,
                ('/usr/sbin/zpool','get','-H','-o','value','bootfs','privatepool'):self.boot,
                ('/usr/sbin/zfs','get','-H','-o','value','guid',ROOT):self.guid,
                ('/usr/sbin/beadm','list','-H'):self.be,
                ('/usr/sbin/modinfo',):self.table,
                ('/sbin/devprop','-s','efi-systype'):['64'],
                ('/sbin/devprop','-s','zfs-bootonce'):self.hint,
                ('/usr/bin/kstat','-p',s.BOOT):[s.BOOT+' '+str(self.stamp)]}[tuple(args)]

    def observe(self, status=0, prior=None):
        self.lines.clear()
        with patch.object(s.sys,'stdin',io.StringIO((prior or '')+'\n')):
            self.assertEqual(s.main(prior is not None),status)
        out='\n'.join(self.lines)
        self.assertIn('HOLD',out)
        for word in ('privatepool','HipsterA',GUID,'18000000','/export/home','ffffffff'):
            self.assertNotIn(word,out)
        if status:
            self.assertNotIn('локального сравнения',out)

    def test_return(self):
        self.observe()
        self.assertIn('1/3',str(self.lines))
        one=self.lines[-2]
        self.observe(3,one)
        self.stamp+=1
        self.observe(0,one)
        two=self.lines[-2]
        self.assertIn('2/3',str(self.lines))
        self.observe(3,two)
        self.stamp=STAMP
        self.observe(3,two)
        self.stamp+=2
        self.observe(0,two)
        self.assertIn('3/3',str(self.lines))
        self.assertNotIn('локального сравнения',str(self.lines))

    def test_loader_hash(self):
        for changed in s.c.BASELINE:
            with self.subTest(path=changed):
                self.digest.side_effect = lambda path: ('f'*64 if path==changed else
                        s.c.BASELINE.get(path,s.probe.ROTFB12))
                self.observe(3)

    def test_denied(self):
        self.euid.return_value=0
        self.observe(2)
        self.euid.return_value=99
        self.observe(2)
        self.euid.return_value=100
        self.kernel.machine='other'
        self.observe(2)
        self.runner.assert_not_called()
        self.kernel.machine='i86pc'
        self.zone=['non-global']
        self.observe(2)
        self.mount.assert_not_called()

    def test_incomplete(self):
        for key,bad in [('stamp','unknown'),('guid',[]),('guid',[str(2**64)]),
                        ('table',[]),('table',MOD[1:3]),('table',MOD[2:]),
                        ('table',MOD+['124 ffffffff 80 7 1 i915n (GPU)']),
                        ('table',MOD+['124 ffffffff 80 7 1 drv/i915n (GPU)']),
                        ('be',['HipsterA;guid;NRT;/;123;static;555']),
                        ('mounts',[]),('hint',['temp']),('boot',[ROOT+'X'])]:
            with self.subTest(key=key,bad=bad),patch.object(self,key,bad):
                self.observe(3)

    def test_root_access(self):
        for opts in ('ro', 'rw,ro', 'nosuid'):
            with self.subTest(opts=opts), patch.object(self,'mounts',[ROOT+' / zfs '+opts+' 0']):
                self.observe(3)

    def test_snapshot_identity(self):
        self.observe()
        marker=self.lines[-2]
        self.stamp+=1
        for key,bad in [('mounts',self.mounts+[ROOT+'/var /var zfs rw 0']),
                        ('be',['HipsterA;different;NR;/;123;static;555']),
                        ('mounts',self.mounts+['privatepool/home /extra zfs ro 0']),
                        ('mounts',[self.mounts[0],self.mounts[1].replace(' rw ',' rw,ro ')]),
                        ('mounts',[self.mounts[0],self.mounts[1].replace(' rw ',' nosuid ')])]:
            with self.subTest(key=key,bad=bad),patch.object(self,key,bad):
                self.observe(3,marker)

    def test_bootonce_multiple(self):
        self.hint=['unexpected','extra']
        self.observe(3)

    def test_change(self):
        self.observe()
        marker=self.lines[-2]
        self.stamp+=1
        for key,bad in [('guid',['2']),('mounts',self.mounts[:1]),('table',MOD[:-1])]:
            with self.subTest(key=key), patch.object(self,key,bad):
                self.observe(3,marker)
        self.cfg.return_value=('есть файл','a'*64)
        self.observe(3,marker)
        self.cfg.return_value=(s.UNKNOWN,None)
        self.observe(3)
        self.digest.side_effect=None
        self.digest.return_value=None
        self.observe(3)

    def test_unstable(self):
        self.mount.side_effect=[self.mounts,self.mounts[:1]]
        self.observe(3)
        self.assertIn('разошлись',str(self.lines))

    def test_malformed(self):
        self.observe()
        one=self.lines[-2]
        for i in range(len(one)):
            self.observe(2,one[:i]+('A' if one[i]!='A' else 'B')+one[i+1:])
        body=s.parse(one)
        repeated=s.token(body+body[24:32])
        self.stamp+=1
        for bad in ('', 'bad', one+one, repeated):
            self.observe(2,bad)

class Archive(unittest.TestCase):
    def test_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'loader.conf'
            self.assertEqual(s.overrides(p),('нет файла',None))
            p.write_text('# boot once\n')
            self.assertEqual(s.overrides(p)[0],'есть файл')
            p.write_text('kernel="local"\n')
            self.assertEqual(s.overrides(p)[0],'проверить загрузку')
            link=p.parent/'link'
            link.symlink_to(p)
            self.assertEqual(s.overrides(link)[0],s.UNKNOWN)
            p.write_bytes(bytes(131073))
            self.assertEqual(s.overrides(p)[0],s.UNKNOWN)

    def test_clean(self):
        if sys.platform!='linux':
            self.skipTest('Linux only, avoid system observation')
        with tempfile.TemporaryDirectory() as tmp:
            def invoke(expected,*args):
                result=sp.run([sys.executable,'-IB',*args],cwd=tmp,capture_output=True,timeout=10)
                self.assertEqual(result.returncode,expected,result.stdout+result.stderr)
            z=Path(tmp)/NAME
            invoke(0,HERE/'pack.py',z)
            invoke(0,z,'--verify')
            invoke(2,z)
            invoke(2,z,'--bad')
            raw=z.read_bytes()
            z.unlink()
            invoke(0,HERE/'pack.py',z)
            self.assertEqual(z.read_bytes(),raw)
            self.assertEqual(list(Path(tmp).iterdir()),[z])
            with zipfile.ZipFile(z) as archive:
                files={name:archive.read(name) for name in archive.namelist()}
            for name in files:
                with zipfile.ZipFile(z,'w') as archive:
                    for n,b in files.items():
                        archive.writestr(n,b+(b'\n' if n==name else b''))
                invoke(2,z,'--verify')
            extra=Path(tmp)/'extra'
            with zipfile.ZipFile(z,'a') as archive:
                archive.writestr('extra',b'')
            invoke(2,z,'--verify')
            self.assertFalse(extra.exists())


if __name__=='__main__':
    unittest.main()
