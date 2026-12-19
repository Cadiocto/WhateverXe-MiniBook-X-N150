"""Install real RC3 + TL13 first. No mutation of the host system."""
from pathlib import Path
import sys,runpy,stat,json
basedir=Path(__file__).parent
rc4pkg=Path(sys.argv.pop()).resolve()
rc3pkg=Path(sys.argv.pop()).resolve()
rc2pkg=Path(sys.argv.pop()).resolve()
previous=Path(sys.argv.pop()).resolve()
candidate=Path(sys.argv.pop()).resolve()
vcheck=runpy.run_path
src0=(basedir/'update-test.py').read_text()
prefix=src0.split('    def nested():')[0]
# Include TL31 per-profile metadata in the full byte, uid, gid and
# mode snapshots from RUN215 onwards. No production user is involved.
pending="    initial=snap()"
assert prefix.count(pending)==1
prefix=prefix.replace(pending,'''    for suffix,data in (('.open','private metadata'),('.forgotten','1'),('.prefs','[false, 9]')):
        f=home/'.config/ax101-wifi/run216'/('a'*64+suffix)
        f.write_text(data)
        f.chmod(0o600)
    initial=snap()''')
assert prefix.endswith('            assert x.capture(root/k)[0]==h\n')
args=sys.argv[:]
sys.argv=[args[0],str(candidate)]
platform217=runpy.run_path(str(basedir/'tl13-platform.py'))
sys.argv=args
exec(compile(prefix+"""
    a.install()
    same_parent()
    u14=load(previous/'update.py','update14')
    z=u14.Upgrade(root,home,previous)
    z.install()
    u2=load(rc2pkg/'update.py','updateRC2')
    q2=u2.Upgrade(root,home,rc2pkg)
    q2.install()
    u3=load(rc3pkg/'update.py','updateTL31')
    q3=u3.Upgrade(root,home,rc3pkg)
    q3.install()
    u4=load(rc4pkg/'update.py','updateTL42')
    q4=u4.Upgrade(root,home,rc4pkg)
    q4.install()
    v=load(candidate/'update.py','update217')
    b=v.Upgrade(root,home,candidate)
    def image():
        return {str(p.relative_to(root)):(v.capture(p) if p.stat().st_size<4194304 else (v.sha(p.read_bytes()),p.stat().st_mode,p.stat().st_uid,p.stat().st_gid)) for p in root.rglob('*') if p.is_file() and b.db not in p.parents}
    if d1:
        x.replace(home/u.AUTO,json.loads(a.snapshot.read_text())['disabled'])
    tl=image()
    with patch.object(v.shutil,'disk_usage',return_value=types.SimpleNamespace(free=0)):
        reject('full disk',b.install)
    assert image()==tl
    z.mark('restored')
    reject('inactive TL14',b.install)
    z.mark('installed')
    assert image()==tl
    q2.mark('restored')
    reject('inactive RC2',b.install)
    q2.mark('installed')
    assert image()==tl
    q3.mark('restored')
    reject('inactive TL31',b.install)
    q3.mark('installed')
    assert image()==tl
    q4.mark('restored')
    reject('inactive TL42',b.install)
    q4.mark('installed')
    assert image()==tl
    bad=root/v.FW
    orig=v.capture(bad)
    v.replace(bad,v.item(b'incorrect',*orig[1:4]))
    reject('wrong firmware',b.install)
    v.replace(bad,orig)
    assert image()==tl
    b.live=True
    b.user=types.SimpleNamespace(pw_name='admin',pw_uid=os.getuid(),pw_gid=os.getgid())
    def check_root(folder):
        assert folder.absolute()==folder.resolve()
        assert folder==candidate or folder==candidate/'app' or root in folder.parents
    def platform217check(user):
        platform217['invoke'](realgtk=True)
    records=[]
    def create(cmd,*args,**kw):
        assert cmd[:2]==['/usr/sbin/beadm','create'] and image()==tl
        records.append(cmd[2])
        if fail=='create':raise RuntimeError('BE failed')
    def listing(cmd,**kw):
        assert cmd==['/usr/sbin/beadm','list','-H',records[-1]] and image()==tl
        return (('other' if fail=='verify' else records[-1])+';uuid;;;0;static;1'+chr(10)).encode()
    with patch.object(v,'secure',check_root),patch.object(v,'platform',platform217check):
        platform217check(b.user)
    with patch.object(v,'secure',check_root),patch.object(v,'platform',lambda u:None),patch.object(subprocess,'run',side_effect=create),patch.object(subprocess,'check_output',side_effect=listing):
        for fail in ('create','verify'):
            reject('BE '+fail,b.install)
            assert image()==tl and not b.snapshot.exists()
        fail=None
        inode=(root/v.MOD).stat().st_ino
        b.install()
        assert (root/v.MOD).stat().st_ino==inode
        assert len(records)==3
        assert json.loads(b.snapshot.read_text())['backup_be']==records[-1]
        inode=(root/v.MOD).stat().st_ino
        b.install()
        assert (root/v.MOD).stat().st_ino==inode
        assert len(records)==3
        final=image()
        assert final[v.MOD][0]==v.sha((candidate/'iwx').read_bytes())==tl[v.MOD][0]
        assert final[v.FW]==tl[v.FW]
        assert not {k for k in set(final)|set(tl) if tl.get(k)!=final.get(k)}-set(v.SCOPE)
        v.replace(root/v.MOD,json.loads(q3.snapshot.read_text())['after'][v.MOD])
        reject('module changed later',b.rollback)
        v.replace(root/v.MOD,final[v.MOD])
        import io,contextlib
        output=io.StringIO()
        with contextlib.redirect_stdout(output):
            b.rollback()
        assert output.getvalue().startswith("ROLLBACK=PASS RUN217-RC4 + TL42 / Tray 1.4.9."),output.getvalue()
        print(output.getvalue(),end="")
        b.rollback()
        assert image()==tl
    b.live=False
    b.user=None
    for target in v.SCOPE:
        original=b.file
        injected=[]
        def fault(k,*args):
            if k==target and args and not injected:
                injected.append(k)
                raise OSError('injected')
            return original(k,*args)
        with patch.object(b,'file',side_effect=fault):
            reject('fault '+target,b.install)
        assert image()==tl and b.status()=='restored' and injected
    # Simulate hard death after any proper prefix of commit; use a fresh object.
    for i in range(len(v.SCOPE)+1):
        for k in v.SCOPE[:i]:
            v.replace(root/k,final[k])
        b.mark('installing')
        v.Upgrade(root,home,candidate).rollback()
        assert image()==tl
    for i in range(len(v.SCOPE)+1):
        for k in v.SCOPE[:len(v.SCOPE)-i]:
            v.replace(root/k,final[k])
        b.mark('rolling_back')
        v.Upgrade(root,home,candidate).rollback()
        assert image()==tl
    q4.rollback()
    q3.rollback()
    q2.rollback()
    z.rollback()
    same_parent()
    a.rollback()
    assert {k:q for k,q in snap().items() if b.db not in Path(k).parents and z.db not in Path(k).parents and q2.db not in Path(k).parents and q3.db not in Path(k).parents and q4.db not in Path(k).parents}==baseline
    tx.rollback()
    assert {k:q for k,q in snap().items() if b.db not in Path(k).parents and z.db not in Path(k).parents and q2.db not in Path(k).parents and q3.db not in Path(k).parents and q4.db not in Path(k).parents}==initial
    print('PASS 217 RC5 -> 217 RC4 TL42 -> 217 RC3 TL31 -> 217 RC2 -> 217 TL14 -> TL13 -> 216 RC3 -> 215, uid/gid/modes, home, FW, late edits, BE, interrupted install and rollback prefixes each',len(v.SCOPE)+1,'D1',d1)
for d1 in (False,True):
    with tempfile.TemporaryDirectory() as td:
        scenario(td,d1)
""",str(basedir/'transaction217.py'),'exec'))
