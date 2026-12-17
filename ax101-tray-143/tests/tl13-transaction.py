"""Extend the existing unmodified RUN215->RC3 fixture to exercise live install decisions.
Run unprivileged with exactly the five arguments of update-test.py.
"""
from pathlib import Path
import runpy,sys,stat
original=Path(__file__).with_name('update-test.py')
prefix=original.read_text().split('    def nested():')[0]
assert prefix.endswith('            assert x.capture(root/k)[0]==h\n')
saved=sys.argv[:]
sys.argv=[saved[0],saved[-1]]
platform_test=runpy.run_path(str(original.with_name('tl13-platform.py')))
sys.argv=saved
# Substitute only platform inputs and machine-specific privilege dependencies.
# Use the actual installer for preflight, BE calls, copying and rollback.
exec(compile(prefix+"""
    a.live=True
    a.base=Path(td)/'protected'
    shutil.copytree(package,a.base)
    a.user=types.SimpleNamespace(pw_name='admin',pw_uid=os.getuid(),pw_gid=os.getgid())
    stage=[]
    captured=[]
    def secure_test(folder):
        # The unprivileged fixture uses caller uid, verify relative parents below td.
        assert folder.absolute()==folder.resolve() and Path(td) in folder.parents
        for parent in (folder,)+tuple(folder.parents):
            if parent==Path(td):break
            if parent.exists():
                st=parent.lstat()
                assert st.st_uid==os.getuid() and stat.S_ISDIR(st.st_mode) and not st.st_mode&0o022
    original_platform=u.platform
    def load_platform(user):
        assert user==a.user
        stage.append('platform')
        # Execute platform() from this installer's source and replay the recorded user layout.
        platform_test['invoke'](profiles=platform_test['REAL'],realgtk=True)
    real_run=subprocess.run
    real_output=subprocess.check_output
    def create(cmd,*args,**kw):
        if cmd[0]!='/usr/sbin/beadm':
            return real_run(cmd,*args,**kw)
        assert cmd[1]=='create' and len(cmd)==3 and kw['check']
        assert snap()==baseline and not a.snapshot.exists()
        stage.append('create')
        captured.append(cmd[2])
        if failure=='create':
            raise subprocess.CalledProcessError(1,cmd)
        return subprocess.CompletedProcess(cmd,0)
    def listing(cmd,*args,**kw):
        if cmd[0]!='/usr/sbin/beadm':
            return real_output(cmd,*args,**kw)
        assert cmd==['/usr/sbin/beadm','list','-H',captured[-1]]
        assert snap()==baseline and not a.snapshot.exists()
        stage.append('verify')
        return (('other' if failure=='verify' else captured[-1])+';uuid;;;0;static;1'+chr(10)).encode()
    with patch.object(u,'secure',secure_test),patch.object(u.os,'setgroups',return_value=None),patch.object(u,'platform',load_platform),patch.object(subprocess,'run',side_effect=create),patch.object(subprocess,'check_output',side_effect=listing):
        for failure in ('create','verify'):
            try:a.install()
            except (subprocess.CalledProcessError,RuntimeError) as err:
                if failure=='create':assert isinstance(err,subprocess.CalledProcessError)
                else:assert 'cannot confirm inactive BE' in str(err)
            else:raise AssertionError('missing refusal')
            assert snap()==baseline and a.status()=='empty' and not a.snapshot.exists()
            same_parent()
            print('PASS BE',failure,'refused before transaction, parent and payload exact')
        failure=None
        a.install()
        assert a.status()=='installed'
        assert a.verify_tx()['backup_be']==captured[-1]
        assert a.snapshot.stat().st_mode&0o777==0o600
        assert (root/u.LIB/'controller.py').read_bytes()==(package/'app/controller.py').read_bytes()
        same_parent()
        after=snap()
        a.install()
        assert snap()==after and len(captured)==3
        assert stage==['platform','create','platform','create','verify','platform','create','verify','platform']
        a.rollback()
        assert baseline==snap()
        same_parent()
        print('PASS verified BE first, install, idempotent retry without extra BE, rollback exact. D1=',d1)
for d1 in (False,True):
    with tempfile.TemporaryDirectory() as td:
        scenario(td,d1)
""",str(original),'exec'))
