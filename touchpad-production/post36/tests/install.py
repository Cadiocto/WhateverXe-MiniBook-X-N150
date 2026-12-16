"""Exercise the actual transaction on a private tree. No system commands."""
from pathlib import Path
import tempfile,sys,os,contextlib
sys.path.insert(0,str(Path('package').resolve()))
import transaction as t
owner=os.getuid(),os.getgid()

def test(upgrade,stop=None):
    labels=[]
    def step(s):
        labels.append(s)
        if s==stop: raise InterruptedError(s)
    with tempfile.TemporaryDirectory() as d:
        disk=Path(d)/'disk';pkg=Path(d)/'pkg'
        for k in t.FILES:
            p=disk/k;p.parent.mkdir(parents=True,exist_ok=True)
        for k in t.MODULES+[t.CONF,'chuwipad.fdi']:
            f=pkg/k;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(k)
        def register(name,aliases):
            with (disk/t.REG[0]).open('a') as f:f.write(name+' 325\n')
            step('partial '+name)
            with (disk/t.REG[2]).open('a') as f:
                for a in aliases:f.write(name+' "'+a+'"\n')
            (disk/t.REG[1]).write_text('updated')
            (disk/'reconfigure').touch()
        for k in t.REG+list(t.RULES):
            (disk/k).write_text('# preserve this\n')
        (disk/'etc/logindevperm').write_text('/dev/vt/console_user 0600 /dev/mouse:/dev/kbd\n')
        (disk/'etc/dacf.conf').write_text('# retain\nusb ms\n'+'\n'.join(t.OLD)+'\n')
        if upgrade:
            for n,a in t.ALIASES.items():register(n,a)
            (disk/'reconfigure').unlink()
            (disk/t.LAST).write_text('previous\n')
            (disk/t.FDI).write_text('previous local policy')
            for k in t.MODULES+[t.CONF]:(disk/k).write_text('existing')
        job=t.Transaction(disk,pkg,owner,register,step)
        saved=job.snapshot()
        try:job.install()
        except InterruptedError:
            assert stop and saved==job.snapshot()
            return
        assert stop is None
        assert (disk/'etc/dacf.conf').read_text()=='# retain\nusb ms\n'
        assert (disk/t.MODULES[0]).stat().st_mode&0o777==0o755
        assert (disk/t.FDI).stat().st_mode&0o777==0o644
        assert (disk/t.REG[2]).read_text().count('"XXXX0000"')==1
        installed=job.snapshot();job.install();assert installed==job.snapshot()
        b=Path(job.marker.read_text().strip())
        old=(b/'etc/dacf.conf').read_bytes();(b/'etc/dacf.conf').write_text('bad')
        try:job.rollback(b)
        except RuntimeError:pass
        else: raise AssertionError('damaged backup accepted')
        assert installed==job.snapshot()
        (b/'etc/dacf.conf').write_bytes(old)
        (disk/'reconfigure').unlink()
        job.rollback(b);assert saved==job.snapshot()
        return labels

for upgrade in (False,True):
    labels=test(upgrade)
    for label in labels:
        if upgrade and label.startswith('partial'):continue
        test(upgrade,label)
    print('PASS upgrade' if upgrade else 'PASS fresh',labels)
