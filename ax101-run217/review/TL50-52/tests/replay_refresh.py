"""Recheck the post-DROP path with automatic scans enabled and without patching thread starts."""
import argparse,sys,tempfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('source',type=Path)
p.add_argument('--app',type=Path)
opt=p.parse_args()
root=opt.source.resolve()
app=opt.app.resolve() if opt.app else root/'app'
sys.path[:0]=[str(app),str(root/'tests')]
import manager,priv,controller,reach,storage,axio
from test_rc5 import Bench, A, B, C
assert __debug__ and sys.platform=='linux'
for mod in (manager,priv,controller,reach,storage,axio):
    assert Path(mod.__file__).resolve().parent==app
for visible in (False,True):
    for target in (B,C):
        with tempfile.TemporaryDirectory() as h:
            b=Bench(h)
            c=b.c
            c.last_good=A
            c.visible=visible
            c.prefs.update(auto=True,refresh=True,switch=False,external=True)
            responses=[]
            def real(name,**kw):
                result=b.call(name,**kw)
                if name=='drain' and not result['rc']:
                    b.s['route_id']='unrelated-route-updated'
                if name=='wpa':
                    responses.append((result.get('stage'),result['rc']))
                return result
            c.call=real
            b.run('join',target)
            for _ in range(180):
                b.tick(1)
                b.run()
            print('visible',visible,'target','same-subnet' if target==B else 'other-subnet',
                  'wpa',responses,'steps',b.steps,'source',b.s['net']==A,'port',b.s.get('port_valid'),
                  'ip',b.s['ip'],'pause',c.join_pause,'blocked',c.blocked,
                  'scans',len(b.ops('scan')),'time',round(b.t,2),'ready',manager.ready(c.sample(c.seq)))
            b.run('renew')
            print('manual_renew steps',b.steps,'ready',manager.ready(c.sample(c.seq)))
            c.close()
