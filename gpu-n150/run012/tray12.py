"""Pinned read-only AX101 UI at 1.4.19. Only settings I/O in a synthetic home."""
from pathlib import Path
import ast,hashlib,sys,json,threading,os,stat,tempfile,re
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'run011'))
import tray_contract11 as old
from git11 import require,oid

REF='c5ac4a4fdcaad1f534aae7b2d48538261dc3d8eb'
BLOBS=dict(desktop='4a3b52fe6591cd8e4b7da098cd3bbc77d00ef5a5',tray='65876bead19fc246e20d8930cb492cb2e1d52428',
           widgets='a0bf733f3a00ca5ef03d6928856a3885fc51c8ee',storage='e345abbc3f30a64113355b7f8f41e57876dd8153')


def test(base,current):
    nodes=[]
    changed=[]
    sums={}
    for key,blob in BLOBS.items():
        b=(current/(key+'.py.txt')).read_bytes()
        require(oid(b)==blob,'pinned '+key)
        sums[key]=hashlib.sha256(b).hexdigest()
        tree=ast.parse(b)
        if key!='storage':
            raw=(base/(key+'.py.txt')).read_bytes()
            require(hashlib.sha256(raw).hexdigest()==old.PINS[key][1],'old '+key)
            funcs=lambda tree:{(n.name,n.lineno):ast.dump(n) for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)}
            a,c=funcs(ast.parse(raw)),funcs(tree)
            require(set(a)==set(c),'function inventory')
            changed.extend(key+'.'+n[0] for n in a if a[n]!=c[n])
        for node in tree.body:
            if key=='desktop' and isinstance(node,ast.ClassDef) and node.name=='Settings':
                nodes.append(node)
            if isinstance(node,ast.FunctionDef) and ((key=='storage' and node.name in ('write','read','held','hold_path'))
                or (key=='desktop' and node.name in ('entry','autostart'))):nodes.append(node)
            if key=='widgets' and isinstance(node,ast.ClassDef) and node.name=='Views':
                nodes.extend(n for n in node.body if isinstance(n,ast.FunctionDef)
                             and n.name in ('full','preference','change_profile','switch'))
    require(changed==['widgets.switch'],'other UI changes')
    env=dict(os=os,stat=stat,re=re,json=json,tempfile=tempfile,threading=threading,AUTO=old.model.AUTO,EXEC=old.model.EXEC)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<pinned settings and callbacks>','exec'),env)
    with tempfile.TemporaryDirectory() as work:
        home=Path(work).resolve()
        p=home/old.model.AUTO
        p.parent.mkdir(parents=True)
        env['write'](p,env['entry'](True))
        profiles=NS(new=home/'store',base=home/'local'/'app')
        profiles.new.mkdir(mode=0o700)
        settings=env['Settings']
        obj=settings(profiles)
        require(obj.values['startup'] and not obj.values['switch'],'defaults')
        view=old.Mock(updating=False,power_wait=False)
        calls=[]
        view.request.side_effect=lambda *v:calls.append(v)
        for k in ('startup','auto','notify','refresh','remember','external','switch'):
            initial=obj.values[k]
            for v in (not initial,initial):
                env['preference'](view,k,v)
                require(calls.pop()==('preference',k,v),'settings callback')
                obj.set(k,v)
                require(settings(profiles).values==obj.values and obj.values[k] is v,'readback')
        view.updating=True
        env['preference'](view,'auto',False)
        require(not calls,'silent update')
        view.updating=False
        env['full'](view,1)
        require(calls.pop()==('refresh',) and view.owner.ctrl.visible,'open full')
        view.window.present.assert_called_once_with()
        for v in (False,True):
            view.power_wait=False
            for _ in range(2):env['switch'](view,None,v)
            require(calls==[('power_on' if v else 'power_off',)],'single dispatch')
            calls.clear()
        for k in ('external','auto'):
            env['hold_path'](profiles.new,k).touch()
            require(settings(profiles).values[k] is False,'interrupted preference')
        for k,v in [('auto',1),('unknown',False)]:
            try:obj.set(k,v)
            except ValueError:pass
            else:raise ValueError('bad preference')
        require(not settings(profiles).values['switch'],'policy restored')
    return dict(ref=REF,sha256=sums,changed_functions=changed,base=old.exercise(base),settings_roundtrips=14,
                requests='mock',storage='temporary home',hardware='NOT TESTED')


if __name__=='__main__':
    print(json.dumps(test(*map(Path,sys.argv[1:])),ensure_ascii=False,indent=2))
