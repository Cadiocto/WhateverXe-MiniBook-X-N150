"""Nonprivileged tests of the exact one-liner, ZIP staging, BE guards, and launch arguments."""
import warnings,contextlib,hashlib,importlib.util,io,os,pwd,shlex,stat,subprocess,sys,tempfile,types,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
src=Path(sys.argv.pop(1)).absolute()
name='AX101-TL13'
archive=src/(name+'.zip')
blob=archive.read_bytes()
digest=hashlib.sha256(blob).hexdigest()
argv=shlex.split((src/'INSTALL-TL13.txt').read_text())
assert argv[:5]==['/usr/bin/python3','-ISB','-X','utf8','-c'] and len(argv)==6 and digest in argv[5]
def load(mod):
    spec=importlib.util.spec_from_file_location(mod,src/name/(mod+'.py'))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m
s=load('start')
u=load('update')
assert os.getuid()!=0,'run on an unprivileged test stand'
class Launcher(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root=Path(td.name).resolve()
        self.home=self.root/'home'
        self.home.mkdir()
        (self.home/'Downloads').mkdir()
        (self.home/'Загрузки').mkdir()
        self.archive=self.home/'Downloads'/archive.name
        self.archive.write_bytes(blob)
    def enter(self,uid=0):
        # Run the unmodified command up to the exact handoff of verified
        # start.py bytes. Redirect the public fallback path to our fixture.
        called=[]
        def execute(code):
            self.assertEqual(env['verified_zip'],blob)
            self.assertEqual(env['expected_sha256'],digest)
            self.assertEqual(code,(src/name/'start.py').read_bytes())
            called.append(True)
        env={'exec':execute,'__name__':'__main__'}
        real=os.path.lexists
        with patch.object(pwd,'getpwnam',return_value=types.SimpleNamespace(pw_dir=str(self.home))), \
             patch.object(os,'getuid',return_value=uid),patch.object(os,'geteuid',return_value=uid), \
             patch.object(os.path,'lexists',side_effect=lambda p:not p.startswith('/var/tmp/') and real(p)):
            exec(argv[5],env)
        self.assertEqual(called,[True])
    def test_command_no_privileges(self):
        p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
        self.assertNotEqual(p.returncode,0)
        self.assertIn(b'STOP root',p.stderr)
    def test_command_download_paths(self):
        self.enter()
        for d in ['Загрузки','']:
            new=self.home/d/archive.name
            self.archive.rename(new);self.archive=new
            self.enter()
    def test_missing_duplicate(self):
        second=self.home/archive.name
        second.write_bytes(blob)
        with self.assertRaises(SystemExit):self.enter()
        second.unlink();self.archive.unlink()
        with self.assertRaises(SystemExit):self.enter()
    def test_digest_before_exec(self):
        self.archive.write_bytes(blob[:-1]+bytes([blob[-1]^1]))
        with self.assertRaisesRegex(SystemExit,'SHA256'):self.enter()
        self.assertFalse((self.root/name).exists())
    def test_link_pipe_offsize(self):
        p=self.home/archive.name
        self.archive.rename(p)
        dest=self.root/'other'
        p.rename(dest)
        self.archive.symlink_to(dest)
        with self.assertRaises(OSError):self.enter()
        self.archive.unlink();os.link(dest,self.archive)
        with self.assertRaises(SystemExit):self.enter()
        self.archive.unlink();os.mkfifo(self.archive)
        with self.assertRaises(SystemExit):self.enter()
        self.archive.unlink();self.archive.write_bytes(b'a'*1048577)
        with self.assertRaises(SystemExit):self.enter()
    def test_real_private_copy_roundtrip(self):
        p=s.stage(self.root,blob,digest)
        self.assertEqual(p,self.root/name/'pkg/update.py')
        self.assertEqual((self.root/name/archive.name).read_bytes(),blob)
        for f in (self.root/name).rglob('*'):
            self.assertEqual(stat.S_IMODE(f.stat().st_mode),0o700 if f.is_dir() else 0o600)
        self.archive.write_bytes(b'changed after verify')
        self.assertEqual(s.stage(self.root,blob,digest),p)
        self.assertEqual(p.read_bytes(),(src/name/'update.py').read_bytes())
    def test_no_overwrite(self):
        p=s.stage(self.root,blob,digest)
        p.write_bytes(b'local changes')
        with self.assertRaises(RuntimeError):s.stage(self.root,blob,digest)
        self.assertEqual(p.read_bytes(),b'local changes')
    def test_forbidden_root_and_tampered_copy(self):
        self.root.chmod(0o777)
        with self.assertRaises(RuntimeError):s.stage(self.root,blob,digest)
        self.root.chmod(0o700)
        with self.assertRaises(RuntimeError):s.stage(self.root,blob,'0'*64)
        real=s.save
        def tamper(p,b):
            real(p,b)
            p.write_bytes(b'x')
        with patch.object(s,'save',side_effect=tamper):
            with self.assertRaisesRegex(RuntimeError,'staged ZIP'):s.stage(self.root,blob,digest)
        self.assertEqual(list(self.root.iterdir()),[self.home])
    def test_forbidden_staging_link(self):
        (self.root/name).symlink_to(self.home)
        with self.assertRaises(RuntimeError):s.stage(self.root,blob,digest)
    def test_hostile_members(self):
        for kind in ['traversal','link','modified','unexpected','abs','duplicate','missing']:
            with self.subTest(kind=kind):
                new=io.BytesIO()
                with warnings.catch_warnings(record=True) as alerts,zipfile.ZipFile(io.BytesIO(blob)) as z,zipfile.ZipFile(new,'w') as w:
                    warnings.simplefilter('always')
                    for m in z.infolist():
                        data=z.read(m)
                        if m.filename==name+'/update.py':
                            if kind=='traversal':m.filename=name+'/../outside'
                            if kind=='link':m.external_attr=0o120777<<16
                            if kind=='modified':data+=b'a'
                            if kind=='unexpected':m.filename=name+'/extra'
                            if kind=='abs':m.filename='/tmp/other'
                            if kind=='duplicate':m.filename=name+'/start.py'
                            if kind=='missing':continue
                        w.writestr(m,data)
                if kind=='duplicate':
                    self.assertTrue(any('Duplicate name' in str(w.message) for w in alerts))
                else:
                    self.assertFalse(alerts)
                b=new.getvalue()
                with self.assertRaises(RuntimeError):s.stage(self.root,b,s.sha(b))
                self.assertEqual(list(self.root.iterdir()),[self.home])
    def test_launch_contract(self):
        path=Path('/root/AX101-TL13/pkg/update.py')
        with patch.object(os,'getuid',return_value=0),patch.object(os,'geteuid',return_value=0), \
             patch.object(os,'umask') as mask,patch.object(os,'chdir'),patch.object(s,'stage',return_value=path) as staged, \
             patch.object(os,'execve') as execute,contextlib.redirect_stdout(io.StringIO()):
            s.launch(blob,digest)
            staged.assert_called_once_with(Path('/root'),blob,digest)
            mask.assert_called_once_with(0o077)
            execute.assert_called_once_with('/usr/bin/python3',['/usr/bin/python3','-I','-B','-X','utf8',str(path),'install','admin'],
                         {'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','HOME':'/root','LC_ALL':'C'})
    def be(self,listing,fail=False):
        name='ax101-pre-tl13-'+('ab'*6)
        with patch.object(os,'urandom',return_value=bytes.fromhex('ab'*6)), \
              patch.object(subprocess,'run',side_effect=OSError() if fail else None) as create, \
              patch.object(subprocess,'check_output',return_value=listing.replace('BE',name).encode()) as query, \
              contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(u.backup_be(),name)
            create.assert_called_once_with(['/usr/sbin/beadm','create',name],cwd='/',env=u.ENV,check=True)
            query.assert_called_once_with(['/usr/sbin/beadm','list','-H',name],cwd='/',env=u.ENV,timeout=30)
    def test_be_illumos(self):
        self.be('BE;uuid;;;0;static;1234\n')
        self.be('BE;uuid;-;;0;static;1234\n')
    def test_be_unknown_or_active(self):
        for x in ('','BE','BE;;','wrong;uuid;;;0;static;234','BE;uuid;NR;/;0;static;1234','BE;uuid;;;0;static;1\nBE;uuid;;;0;static;2'):
            with self.assertRaises(RuntimeError):self.be(x)
        with self.assertRaises(OSError):self.be('',True)
if __name__=='__main__':unittest.main(verbosity=2)
