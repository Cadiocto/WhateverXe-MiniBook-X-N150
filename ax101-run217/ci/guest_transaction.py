"""OpenIndiana temporary tree, real new iwx, synthetic parent. No host paths."""
import sys,os,zipfile,tempfile
from pathlib import Path
from unittest.mock import patch
src=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src))
import package
import importlib.util
assert os.uname().version=='illumos-c893fd03ad'
with tempfile.TemporaryDirectory() as d:
    base=Path(d).resolve()
    root=base/'root'
    home=base/'home'
    home.mkdir()
    module=Path(sys.argv[1])
    release=base/'release'
    package.build(release,sys.argv[2],module,sys.argv[2],sys.argv[3])
    with zipfile.ZipFile(release/'AX101-RUN217-Installer.zip') as archive:
        archive.extractall(release)
    pkg=release/'AX101-RUN217-Installer'
    spec=importlib.util.spec_from_file_location('packed_rc4',pkg/'update.py')
    u=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(u)
    tx=u.Upgrade(root,home,pkg)
    old={}
    for k in u.SCOPE:
        p=root/k
        p.parent.mkdir(parents=True,exist_ok=True)
        if p.name not in ('survey.py','reach.py'):
            old[k]=u.item(('fixture '+k).encode(),0o444,os.getuid(),os.getgid())
            u.replace(p,old[k])
    with patch.object(u.Upgrade,'parent',return_value=('fixture',old)):
        tx.install()
        tx.install()
        assert (root/u.MOD).read_bytes()==module.read_bytes()
        import io,contextlib
        output=io.StringIO()
        with contextlib.redirect_stdout(output):
            tx.rollback()
        assert output.getvalue().startswith("ROLLBACK=PASS RUN217-RC3 + TL31 / Tray 1.4.7."),output.getvalue()
        print(output.getvalue(),end="")
        for k in u.SCOPE:
            assert tx.file(k)==old.get(k)
        real=tx.file
        def fail(k,*args):
            if k==u.MOD and args:
                raise OSError('fixture')
            return real(k,*args)
        with patch.object(tx,'file',side_effect=fail):
            try:
                tx.install()
            except OSError as exc:
                assert str(exc)=='fixture'
            else:
                raise AssertionError('missing failure')
        assert tx.status()=='restored'
        for k in u.SCOPE:
            assert tx.file(k)==old.get(k)
    print('OI_RUN217_TRANSACTION=PASS temporary tree, synthetic parent, native iwx, retry, rollback and module write fault')
