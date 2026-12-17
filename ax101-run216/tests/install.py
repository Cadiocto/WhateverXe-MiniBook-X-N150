"""Filesystem tests only. No SMF or network mutation on the host."""
import os,sys,shutil,tempfile,json
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'install'))
import setup as x
sys.path.insert(0,str(ROOT/'app'))
import telemetry

def test_layout():
    # Target SUNWcs.p5m: var/adm group=sys mode=0775. A transaction or
    # trusted system journal must not depend on a group-writeable parent.
    import stat
    from types import SimpleNamespace
    def st(p):
        return SimpleNamespace(st_uid=0,st_mode=stat.S_IFDIR | (0o775 if str(p)=='/var/adm' else 0o755))
    with patch.object(Path,'resolve',Path.absolute),patch.object(Path,'exists',lambda p:True),patch.object(Path,'lstat',st):
        try:
            x.secure(Path('/var/adm/ax101-run216'))
        except RuntimeError as exc:
            assert 'unsafe system directory /var/adm' in str(exc)
        else:
            raise AssertionError('did not reject group-writeable ancestor')
        assert telemetry.SYSTEM==Path('/')/x.LOG
        for key in [x.DB,x.LOG]:
            x.secure(Path('/')/key)
            assert (Path('/')/key).parent==Path('/var/opt')
    print('SUNWCS_DIRECTORY_POLICY=PASS')

test_layout()
old=Path(sys.argv[1]).absolute()
real=len(sys.argv)>2
def manifest(base):
    (base/'SHA256SUMS').write_text(''.join(x.sha(p.read_bytes())+'  '+p.relative_to(base).as_posix()+'\n'
                  for p in sorted(base.rglob('*')) if p.is_file() and p.name!='SHA256SUMS'))
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'oi';home=root/'export/home/user'
    base=Path(tmp)/'installer'
    if real:
        shutil.copytree(sys.argv[2],base)
    else:
        shutil.copytree(ROOT/'app',base/'app',ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copyfile('/usr/bin/true',base/'iwx')
        shutil.copyfile(old/'payload'/Path(x.FW).name,base/Path(x.FW).name)
        manifest(base)
    def put(p,data,mode):
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data);p.chmod(mode)
    for k in (x.MOD,x.FW):
        put(root/k,(old/'payload'/Path(k).name).read_bytes(),0o644)
        assert x.capture(root/k)[0]==x.OLD[k]
    for k,p in ((x.HELP,root/x.HELP),('@app',home/x.APP)):
        app=k=='@app'
        path=os.environ.get('TRAY_215')
        if path:
            data=(Path(path)/('ax101-wifi-tray.py' if app else 'ax101-wifi-priv')).read_bytes()
            assert x.sha(data)==(x.OLDAPP if app else x.OLD[x.HELP])
        else:
            data=b'RUN215 isolated fixture'
            if app:x.OLDAPP=x.sha(data)
            else:x.OLD[k]=x.sha(data)
        put(p,data,0o755 if app else 0o555)
    for name in ['etc/security/exec_attr','etc/security/prof_attr','etc/user_attr','etc/driver_aliases','etc/name_to_major',
                 'export/home/user/.config/ax101-wifi/profiles/fixture.json','export/home/user/.local/share/ax101-diagnostics/sessions/old']:
        put(root/name,b'keep',0o600)
    def snap():
        return {str(p):x.capture(p) for p in root.rglob('*') if p.is_file() and root/x.DB not in p.parents}
    tx=x.Upgrade(root,home,base)
    for d1 in [False,True]:
        desktop=('Exec='+str(home/x.APP)+'\n').encode()
        if d1:
            desktop=('Exec=/usr/bin/python3 '+str(home/'.local/share/ax101-diagnostics/ax101-diag.py')+' launch\n').encode()
            put(home/'.local/share/ax101-diagnostics/autostart.diagnostic',desktop,0o600)
        put(home/x.AUTO,desktop,0o644)
        before=snap()
        tx.install()
        assert (root/x.MOD).read_bytes()==(base/'iwx').read_bytes()
        assert (home/x.AUTO).read_bytes().count(b'Exec=')==1
        tx.install()
        record=json.loads(tx.snapshot.read_text())
        after=snap()
        (home/x.AUTO).write_bytes(b'drift')
        try:tx.restore_home(root);raise AssertionError()
        except RuntimeError as err:assert 'subsequent change' in str(err)
        assert x.capture(home/x.APP)==after[str(home/x.APP)]
        x.replace(home/x.AUTO,record['after']['@'+x.AUTO])
        tx.restore_home(root)
        tx.restore_home(root)
        for key in [x.APP,x.AUTO]:
            assert x.capture(home/key)==before[str(home/key)]
            x.replace(home/key,record['after']['@'+key])
        assert snap()==after
        module=(root/x.MOD).read_bytes()
        (root/x.MOD).write_bytes(b'drift')
        try:tx.rollback();raise AssertionError()
        except RuntimeError as err:assert 'subsequent change' in str(err)
        (root/x.MOD).write_bytes(module)
        tx.rollback()
        assert snap()==before
        try:tx.rollback();raise AssertionError()
        except RuntimeError:pass
        xreplace=x.replace
        def fail(p,e):
            if p==root/x.MAN and e:
                assert tx.snapshot.exists()
                raise OSError('injected')
            xreplace(p,e)
        with patch.object(x,'replace',fail):
            try:tx.install();raise AssertionError()
            except OSError:pass
        assert snap()==before and tx.status()=='restored'
    (base/'iwx').write_bytes(b'bad')
    try:tx.install();raise AssertionError()
    except RuntimeError as err:assert 'checksum' in str(err)
    assert snap()==before
    print('INSTALL_ROLLBACK=PASS D1=PASS DRIFT=PASS BACKUP=PASS INJECTED_FAILURE=PASS')
    print('RUN215_NATIVE_MODULE=verified RUN216_MODULE='+('native' if real else 'host ELF fixture')+' APP215='+('original' if path else 'fixture'))
