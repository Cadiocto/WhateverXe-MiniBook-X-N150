from pathlib import Path
import tempfile,unittest,runpy,types,os,io,sys
from unittest.mock import patch
m=runpy.run_path('check1a.py',run_name='fixture')
p=m['parse_mounts']
b=m['be']
f=m['bootfs']
cmd=m['run']
d=m['digest']
main=m['main']
dataset=m['dataset']
r='poolQ/ROOT/SystemA'
row=r+'\t/\tzfs\trw,atime\t33'
be='SystemA;hidden;NR;/;1024;static;222'
alt='SystemB;hidden2;;;100;static;501'
class Check(unittest.TestCase):
 def test_root(self):
    self.assertEqual(p([row])['/'][0],r)
    for lines in ([],[row,row],[row.replace('zfs','ufs')],[row,'invalid'],[row.replace('poolQ','-bad')],[row.replace('ROOT','..')]):
        self.assertEqual(p(lines),{})
 def test_bootfs(self):
    self.assertEqual(f(r,[r]),'совпадает')
    self.assertEqual(f(r,[r+'x']),'РАЗЛИЧАЮТСЯ')
    for v in ([],['-'],[''],['a/../b'],[r,r]):
        self.assertEqual(f(r,v),m['MISSING'])
 def test_be(self):
    self.assertIn('согласованы',b(r,[be,alt]))
    self.assertIn('есть T', b(r,[be,alt.replace(';;;',';T;;')]))
    self.assertEqual(b(r,[be,be]),m['MISSING'])
    self.assertEqual(b(r,[be,'broken']),m['MISSING'])
    self.assertEqual(b(r,[be.replace('NR','N'),alt.replace(';;;',';R;;')]),'РАСХОЖДЕНИЕ')
    self.assertEqual(b('pool/ROOT/New',[be,alt]),'РАСХОЖДЕНИЕ')
 def test_mounts(self):
    inv=m['inventory'](p([row,'disk/other\t/export\tzfs\trw\t33','/a\t/var/tmp\tlofs\trw\t33',r+'/var\t/var\tzfs\trw\t33']))
    self.assertIn('BE 1',inv[1]); self.assertIn('монтирований 1',inv[1])
    self.assertIn('/export/home',inv[2]); self.assertIn('/var',inv[2])
    self.assertNotIn('disk',str(inv))
 def test_hash(self):
    import hashlib
    self.assertEqual(len(m['BASELINE']),7)
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/'source'
        src.write_bytes(b'loader file')
        self.assertEqual(d(src),hashlib.sha256(src.read_bytes()).hexdigest())
        x=Path(td)/'link'
        x.symlink_to(src)
        self.assertIsNone(d(x)); self.assertIsNone(d(td)); self.assertIsNone(d(td+'/nothing'))
 def test_malformed_data(self):
    for s in ('bad','-n/BOOT', 'p/..', 'p/abc;cmd','/tmp/s','dev/','p/abc\nwhatever','p/a?b','p/a b'):
        self.assertFalse(dataset(s))
 def test_command_error(self):
    with patch('subprocess.run',side_effect=OSError):
        self.assertEqual(cmd(['/invalid']),[])
 def checkrun(self,uid=100,zone='global',drift=False):
    calls=[]
    def invoke(aa,**kw):
        calls.append(aa)
        out={'/usr/bin/zonename':zone,'/usr/sbin/zpool':r,'/usr/sbin/beadm':be+'\n'+alt,'/sbin/devprop':'64' if aa[-1]=='efi-systype' else 'sensitive-name'}[aa[0]]
        return types.SimpleNamespace(returncode=0,stdout=(out+'\n').encode())
    buf=io.BytesIO()
    with patch('os.geteuid',return_value=uid),patch('os.getuid',return_value=uid),patch('os.uname',return_value=os.uname_result(('SunOS','private-host','5.11','revision','i86pc'))),patch('subprocess.run',side_effect=invoke),patch.object(sys,'argv',['test']),patch.object(sys,'stdout',types.SimpleNamespace(buffer=buf)),patch.dict(main.__globals__,{'read_mounts':unittest.mock.Mock(side_effect=[[row],[row+'z' if drift else row]]),'digest':lambda path:m['BASELINE'].get(path)}):
        ret=main()
    return ret,buf.getvalue().decode(),calls
 def test_root_refusal(self):
    self.assertEqual(self.checkrun(uid=0)[2],[])
 def test_zone(self):
    self.assertEqual(len(self.checkrun(zone='other')[2]),1)
 def test_drift(self):
    self.assertIn('bootfs  не установлено',self.checkrun(drift=True)[1])
 def test_observation(self):
    rc,s,calls=self.checkrun()
    self.assertEqual(rc,0)
    self.assertEqual(calls,[['/usr/bin/zonename'],['/usr/sbin/zpool','get','-H','-o','value','bootfs','poolQ'],['/usr/sbin/beadm','list','-H'],['/sbin/devprop','-s','efi-systype'],['/sbin/devprop','-s','zfs-bootonce']])
    for key in ('hidden','SystemA','private-host','sensitive-name','poolQ'):
        self.assertNotIn(key,s)
    for key in ('HOLD','совпало 7','обнаружен','EFI','bootfs  совпадает'):
        self.assertIn(key,s)
if __name__=='__main__':unittest.main(verbosity=2)
