"""Two real Transaction instances in a disposable tree. Optional extracted P40 and P45 packages."""
import tempfile,sys,os,shutil
from pathlib import Path
sys.path.insert(0,str(Path('package').resolve()))
import transaction as t
owner=os.getuid(),os.getgid()
with tempfile.TemporaryDirectory() as d:
    disk=Path(d)/'disk'
    for k in t.FILES:
        (disk/k).parent.mkdir(parents=True,exist_ok=True)
    for k in t.REG+list(t.RULES):
        (disk/k).write_text('# preserve this\n')
    (disk/'etc/logindevperm').write_text('/dev/vt/console_user 0600 /dev/mouse:/dev/kbd\n')
    (disk/'etc/dacf.conf').write_text('# preserve this\nusb ms\n')
    (disk/'etc/driver_aliases').chmod(0o640)
    def register(name,aliases):
        with (disk/t.REG[0]).open('a') as f:f.write(name+' 325\n')
        with (disk/t.REG[2]).open('a') as f:
            for a in aliases:f.write(name+' "'+a+'"\n')
    def blocked(*args):raise AssertionError('unexpected registration')
    def package(i):
        if len(sys.argv)>1:
            pkg=Path(sys.argv[i])
            for k in t.MODULES:assert (pkg/k).read_bytes()[:6]==b'\x7fELF\x02\x01'
            return pkg
        pkg=Path(d)/str(i)
        for k in t.MODULES+[t.CONF]:
            f=pkg/k;f.parent.mkdir(parents=True,exist_ok=True)
            f.write_text(k+(str(i) if k.endswith('tp_iichid') else ''))
        shutil.copyfile('package/chuwipad.fdi',pkg/'chuwipad.fdi')
        return pkg
    a=t.Transaction(disk,package(1),owner,register)
    start=a.snapshot()
    a.install();old=Path(a.marker.read_text().strip())
    (disk/'reconfigure').unlink()
    before=a.snapshot()
    def step(k):
        saved=Path((disk/t.BASE).as_posix())
        b=next(x for x in saved.iterdir() if x.is_dir() and x!=old)
        assert all(t.read(b/k)==attrs for k,attrs in before.items())
    b=t.Transaction(disk,package(2),owner,blocked,step)
    b.install();after=b.snapshot()
    assert before[t.MODULES[-1]]!=after[t.MODULES[-1]]
    assert all(before[k]==after[k] for k in t.REG+list(t.RULES)+[t.FDI,t.CONF])
    last=Path(b.marker.read_text().strip())
    assert old!=last
    b.install();assert b.snapshot()==after
    try:a.rollback(old)
    except RuntimeError as err:assert 'LIFO' in str(err)
    else:raise AssertionError('stale backup accepted')
    (disk/'reconfigure').unlink()
    f=disk/t.REG[2]
    prior=f.read_bytes();f.write_bytes(prior+b'# edit\n')
    snap=b.snapshot()
    try:b.rollback(last)
    except RuntimeError as err:assert 'post-install edit' in str(err)
    else:raise AssertionError('later edit overwritten')
    assert snap==b.snapshot()
    f.write_bytes(prior)
    for _ in range(2):
        b.rollback(last);assert b.snapshot()==before
    print('restored',before[t.MODULES[-1]])
    a.rollback(old);assert a.snapshot()==start
    print('PASS P40 to P45, backup before writes, idempotence, LIFO, drift, USB rules, attributes, exact revert',
          'native ELF' if len(sys.argv)>1 else 'fixture')
