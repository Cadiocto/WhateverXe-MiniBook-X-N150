"""Additional transaction. Reuse exactly the prior history builder through TL42."""
import sys,os
from pathlib import Path
assert __debug__ and os.getuid()
basedir=Path(__file__).parent
tl62=Path(sys.argv.pop()).resolve()
baseversion=sys.argv.pop()
assert baseversion in ('1.4.15','1.4.17','1.4.19','1.4.20')
code=(basedir/'transaction217.py').read_text().split('    tl=image()')[0]
assert code.endswith("        x.replace(home/u.AUTO,json.loads(a.snapshot.read_text())['disabled'])\n")
suffix='''
    u62=load(tl62/'update.py','prior62')
    previous62=u62.Upgrade(root,home,tl62)
    def assets():
        return {k:v.capture(root/k) for k in list(v.SCOPE)+[v.FW]}
    parent=assets()
    previous62.install()
    assert previous62.status()=='installed'
    def readback(version,operation='read'):
        subprocess.run(['/usr/bin/python3','-IB',str(basedir/'profile64.py'),str(root/v.LIB),
                       str(home),version,operation],check=True)
    for folder in ('','profiles','run216'):
        (home/'.config/ax101-wifi'/folder).chmod(0o700)
    readback(baseversion,'seed')
    def owner():
        return {str(p):v.capture(p) for p in home.rglob('*') if p.is_file()}
    frozen=owner()
    reject('direct install before rollback',b.install)
    readback(baseversion)
    previous62.rollback()
    assert owner()==frozen and assets()==parent
    readback('1.4.9')
    b.install()
    assert b.status()=='installed' and owner()==frozen
    readback('1.4.21')
    assert owner()==frozen and assets()[v.MOD]==parent[v.MOD] and assets()[v.FW]==parent[v.FW]
    b.rollback()
    assert owner()==frozen and assets()==parent
    readback('1.4.9')
    assert owner()==frozen
    print('MIGRATION76=PASS',{'1.4.15':'TL62','1.4.17':'TL66','1.4.19':'TL72','1.4.20':'TL74'}[baseversion],'-> TL42 -> TL76 -> TL42 D1',d1)
for d1 in (False,True):
    with tempfile.TemporaryDirectory() as td:scenario(td,d1)
""",str(basedir/'migration64.py'),'exec'))
'''
exec(compile(code+suffix,str(basedir/'migration64.py'),'exec'))
