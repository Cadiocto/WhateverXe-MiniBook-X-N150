"""Kill a real process at detached DROP and new START boundaries, synthetic network."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from tl57_paths import scene,go,lost,manager,B,C,controller,storage,priv,patch,label
from types import SimpleNamespace
import signal,os,tempfile,json,time
cases=('prior','intent_write','intent_saved','drop_sent','drop_reply','pre_wpa','post_wpa',
       'start_sent','start_reply','start_receipt','bound_seen','bound_saved','published','post_revoke','post_boot','post_other','post_expiry',
       'post_policy','post_substitute','restart_again')
def run(stage):
    with scene() as b:
        go(b)
        lost(b)
        prev=b.c.call
        state=b.home/'snapshot.fixture'
        pid=os.fork()
        if pid==0:
            def at(k):
                if stage==k or k=='post_wpa' and (stage.startswith('post_') or stage=='restart_again'):
                    state.write_text(json.dumps([b.s,b.t,b.revision,b.steps]))
                    os.kill(os.getpid(),signal.SIGKILL)
            def command(name,**kw):
                if name=='wpa':at('pre_wpa')
                r=prev(name,**kw)
                if name=='drain':at('drop_reply')
                if name=='wpa':at('post_wpa')
                if name=='fresh':at('start_reply')
                if name=='status' and b.s['net']==B and b.s['ip']:at('bound_seen')
                return r
            old=b.run_os
            def oscall(cmd,seconds):
                r=old(cmd,seconds)
                if cmd==priv.IFC+['drop','wait','4']:at('drop_sent')
                if cmd==priv.IFC+['start','wait','0']:at('start_sent')
                return r
            write=storage.save_guard
            def save(folder,g):
                intent=g.get('client',{}).get('lost') and not b.s['net']
                if intent:at('intent_write')
                r=write(folder,g)
                if intent:at('intent_saved')
                if g.get('client') and b.s['net']==B:
                    if g.get('confirmed'):at('bound_saved')
                    elif g.get('issued'):at('start_receipt')
                return r
            b.run_os=oscall
            b.c.call=command
            with patch.object(controller,'save_guard',save),patch.object(storage,'save_guard',save):
                at('prior')
                b.run()
                assert manager.ready(b.sample())
                at('published')
            os._exit(5)
        status=os.waitpid(pid,0)[1]
        assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGKILL,stage
        b.s,b.t,b.revision,actions=json.loads(state.read_text())
        b.c.close()
        b.steps=[]
        b.actions=[]
        if stage=='post_revoke':b.c.settings.profile(B,(False,0))
        if stage=='post_policy':b.c.settings.set('auto',False)
        if stage=='post_other':b.client='other';b.s.update(lease='SELECTING',rcs={'dhcp':0})
        if stage=='post_expiry':b.tick(80)
        if stage=='post_substitute':b.p.save(B,'4'*64)
        b.new()
        b.c.boot=('f' if stage=='post_boot' else 'd')*12
        if stage=='restart_again':
            assert not manager.ready(b.sample())
            pid=os.fork()
            if pid==0:
                def before_dispatch(name,**kw):
                    if name=='fresh':os.kill(os.getpid(),signal.SIGKILL)
                    return prev(name,**kw)
                b.c.call=before_dispatch
                b.run()
                os._exit(5)
            assert os.waitpid(pid,0)[1]==signal.SIGKILL
            b.c.close()
            b.new()
            b.c.boot='d'*12
        if b.s['lease']=='SELECTING':b.reply()
        b.tick(1)
        b.run()
        b.settle(40)
        good=manager.ready(b.sample()) and b.s['net']==B
        wanted=(stage not in ('intent_saved','start_sent','start_reply','restart_again') and
                (not stage.startswith('post_') or stage=='post_wpa'))
        print('KILL57',stage,actions,'then',b.steps,'local',good,flush=True)
        assert bool(good)==wanted,stage
        assert (actions+b.steps).count('drop')<=2 and (actions+b.steps).count('start')<=2
        assert not any(b.ops(k) for k in ('open','leave','radio_off','radio_on','renew'))
        if not wanted:assert not set(b.steps)&{'drop','start','wpa'}
        else:assert (actions+b.steps).count('wpa')==2
assert __debug__ and os.getuid()!=0
for point in cases:
    with tempfile.TemporaryFile() as lock:
        fd=lock.fileno()
        original=os.fstat
        def statfixture(n):
            info=original(n)
            return SimpleNamespace(st_mode=info.st_mode,st_uid=0,st_nlink=1) if n==fd else info
        with patch.object(priv,'_control',fd),patch.object(os,'fstat',statfixture):
            run(point)
print('PROCESS57=PASS',len(cases))
