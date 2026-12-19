"""SIGKILL real clients. A private regular file models only the helper lock.
The synthetic RF peer survives by snapshot. No secrets or real devices."""
import os,sys,pathlib,tempfile,signal,json
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).parent.resolve()))
from paths60 import A,B,C,D,M,row,scene,priv,storage,manager,lost
from tl57_paths import controller
cases=('observed','before_save','spent','drop','drained','radio','started','returned',
       'accepted','confirmed','revoked','new_agent','new_boot')
def run(source,stage):
    with scene(auto=False) as b:
        b.delay=.2
        if source==C:b.c.settings.profile(C,(False,0))
        b.aps[:]=[row(A),row(B),row(D),dict(row(M if source==M else C),psk=True)]
        b.run('scan')
        if source==D:b.run('join_open',D,False)
        else:b.run('join',source)
        assert b.s['net']==source and manager.ready(b.sample())
        b.tick(181)
        b.run('scan')
        if source==M:assert not b.c.binding
        file=b.home/'device.fixture'
        prev=b.c.call
        b.steps.clear()
        pid=os.fork()
        if pid==0:
            try:
                def cut(at):
                    if at==stage or at=='observed' and stage in ('new_agent','revoked','new_boot'):
                        file.write_text(json.dumps((b.s,b.t,b.revision,b.steps)))
                        os.kill(os.getpid(),signal.SIGKILL)
                write=storage.save_guard
                def save(folder,g):
                    client=g.get('client')
                    spending=client and client['lost'] and b.s['net']==source
                    if spending:cut('before_save')
                    result=write(folder,g)
                    if spending:cut('spent')
                    if client and b.s['net']==B and g['issued']:
                        cut('confirmed' if g['confirmed'] else 'accepted')
                    return result
                old=b.run_os
                def system(cmd,sec):
                    result=old(cmd,sec)
                    if cmd==priv.IFC+['drop','wait','4']:cut('drop')
                    if cmd==priv.IFC+['start','wait','0']:cut('started')
                    return result
                def command(name,**kw):
                    r=prev(name,**kw)
                    if name=='drain':cut('drained')
                    if name=='wpa':cut('radio')
                    if name=='fresh':cut('returned')
                    return r
                b.run_os=system
                b.c.call=command
                with patch.object(controller,'save_guard',save),patch.object(storage,'save_guard',save):
                    cut('observed')
                    b.run('join',B)
            finally:os._exit(5)
        status=os.waitpid(pid,0)[1]
        assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGKILL,(source,stage)
        b.s,b.t,b.revision,actions=json.loads(file.read_text())
        b.c.close()
        if stage=='revoked':
            if source==D:b.p.forget(D)
            elif source==M:b.c.settings.profile(C,(False,0))
            else:b.p.save(C,'2'*64)
        if stage=='new_agent':b.client='other'
        b.p=storage.Profiles(b.home)
        b.new()
        b.c.boot=('e' if stage=='new_boot' else 'd')*12
        if b.s['lease']=='SELECTING':b.reply()
        b.tick(2)
        b.run()
        b.tick(4)
        b.run('scan')
        assert not b.c.prefs['auto'] and not b.c.prefs['switch']
        assert not set(b.steps)&{'drop','wpa','start','renew','open'},(stage,b.steps)
        target=A if b.s['net']==B else B
        if stage in ('observed','revoked','new_agent','new_boot'):
            lost(b,target)
            b.tick(3)
            b.run('scan')
        if stage in ('started','returned'):assert not manager.ready(b.sample())
        b.run('join',target)
        good=manager.ready(b.sample()) and b.s['net']==target
        print('KILL60',('Cprime' if source==M else 'C' if source==C else 'D'),stage,actions,'then',b.steps,'local',bool(good),flush=True)
        allowed=stage in ('observed','before_save','accepted','confirmed')
        if allowed:
            assert good and b.steps[-5:]==['drop','wpa','cache','start','ACK']
        elif stage in ('radio','drop','drained'):
            # No occupied client can be removed. A new explicit action
            # from an independently vacant port may proceed.
            assert good and b.steps==['wpa','cache','start','ACK']
        else:
            assert not good and not set(b.steps)&{'drop','wpa','start','renew','open'}
        assert b.steps.count('start')<=1 and b.steps.count('drop')<=1
        assert not set(actions+b.steps)&{'renew','open','leave','radio_on','radio_off'}
assert __debug__ and os.getuid()!=0
for src in (C,D,M):
    for point in cases:
        with tempfile.TemporaryFile() as lock:
            fd=lock.fileno()
            original=os.fstat
            def statfixture(n):
                info=original(n)
                return SimpleNamespace(st_mode=info.st_mode,st_uid=0,st_nlink=1) if n==fd else info
            with patch.object(priv,'_control',fd),patch.object(os,'fstat',statfixture):
                run(src,point)
print('PROCESS60=PASS',3*len(cases))
