"""Reproduce the two RC3 decisions by executing the unmodified RC3 controller."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).absolute()/'app'))
import controller,storage,axio
assert axio.V=='1.4.2'
with tempfile.TemporaryDirectory() as td:
    p=storage.Profiles(Path(td))
    strong=['Strong','02:00:00:00:00:01','wpa']
    last=['Last','02:00:00:00:00:02','wpa']
    for n in (strong,last):
        p.save(n,'2'*64)
    def run(aps):
        calls=[]
        clock=[0]
        def call(k,**kw):
            calls.append((k,kw.get('net')))
            if k=='scan':return dict(rc=0,aps=aps)
            if k=='wpa':return dict(rc=124)
            return dict(rc=0,state=dict(net=None,present=True,abi=True,ip=False,route=False,managed=False,lease='INIT',config='dhcp'))
        def pause(d):clock[0]+=d
        c=controller.Controller(p,lambda *a:None,lambda *a,**kw:None,call,lambda:clock[0],pause)
        c.work(0,'poll',())
        assert not any(k=='scan' for k,n in calls)
        assert [n for k,n in calls if k=='wpa']==[last]
    run([])
    run([dict(net=strong,signal='excellent')])
    print('RC3 reproduced: empty air and stronger alternate both resulted in WPA(last) without scan.')
    data=Path(sys.argv[1],'app','tray.py').read_text()
    assert 'fcntl.lockf' in data and '--show' not in data and '--autostart' not in data
    print('RC3 static: lockf, no --show or --autostart command protocol.')
