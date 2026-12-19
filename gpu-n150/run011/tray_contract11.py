"""Offline selected AX101 UI functions. No program startup, storage, manager or network."""
import ast,hashlib,os,stat,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import integration11 as model
from git11 import read,require,oid

HERE=Path(__file__).resolve().parent
PINS={
    'desktop':('waapp','0f4fd284db285b2036283032185b0a23a66ec79c186b1e4e6e6a121f132fad12'),
    'tray':('watray.py','2620ee230667fb69339d6dec75a96c3fa4a21ab93fd97a98285dd5cc55b5aa1a'),
    'widgets':('wawidgets.py','e43147fae2696b7d51c1f9b3220f9e6a6873eba07c8e433de73e09ec12a92edf')}
REF='5786c4d4e169e7199184c744a1d912e7e29708f6'


def functions(folder,key,names,group=None):
    k,digest=PINS[key]
    rec=read(HERE.parent/'evidence/run011/references11.json')['wifi'][k]
    file=folder/(key+'.py.txt')
    raw=file.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==digest and oid(raw)==rec['blob'] and
            rec['path']=='ax101-run217/app/'+key+'.py' and rec['ref']==REF,'UI identity')
    tree=ast.parse(raw)
    if group:
        tree,=[node for node in tree.body if isinstance(node,ast.ClassDef) and node.name==group]
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    require(sorted(n.name for n in selected)==sorted(names),'UI selection')
    return selected


def exercise(folder):
    operations=[]
    buttons={}
    icon=Mock()
    def button(name,action):
        require(name not in buttons,'duplicate control')
        buttons[name]=action
        return name
    owner=Mock()
    owner.report.side_effect=lambda flag:operations.append(['report',flag])
    owner.folder.side_effect=lambda:operations.append(['folder'])
    view=NS(owner=owner,request=lambda name:operations.append(['request',name]))
    def imports(name,globals,locals,fromlist,level):
        require(name=='widgets' and fromlist==('Views',) and level==0,'unexpected UI import')
        return NS(Views=lambda tray:tray.view)
    # Only use the selected functions. Their collaborators are test doubles.
    callbacks={}
    icon.connect.side_effect=lambda name,func:callbacks.update({name:func})
    env=dict(__builtins__=dict(__import__=imports,max=max,min=min,PermissionError=PermissionError,ValueError=ValueError),
             stat=stat,os=NS(getuid=os.getuid),AUTO=model.AUTO,EXEC=model.EXEC,V='1.4.18',
             Profiles=lambda home:home,Manager=None,GLib=NS(idle_add=lambda f:f()),
             Gtk=NS(StatusIcon=NS(new_from_icon_name=lambda name:icon),main_quit=lambda:operations.append(['exit'])),
             Pango=NS(WrapMode=NS(WORD_CHAR=0)),box=Mock(),put=lambda page,item:item,label=Mock(),
             button=button,ready=lambda s:s['ready'],safe=lambda s:True,ip_issue=lambda s:None,
             measurement=lambda s,k,i:i.get('state'),level=lambda s:s)
    parts=functions(folder,'desktop',['entry','autostart'])
    parts+=functions(folder,'tray',['__init__','quit','reported'],'Tray')
    parts+=functions(folder,'widgets',['diagnostics'],'Views')
    parts+=functions(folder,'widgets',['tooltip','describe','issue_text','pause_text','band','signal','position'])
    exec(compile(ast.Module(body=parts,type_ignores=[]),'<pinned GUI functions>','exec'),env)
    with tempfile.TemporaryDirectory() as w:
        home=Path(w).resolve()
        p=home/model.AUTO
        p.parent.mkdir(parents=True)
        for disabled in [True,False]:
            p.write_bytes(env['entry'](True,disabled).encode())
            p.chmod(0o600)
            require(p.read_bytes()==model.entry(disabled) and env['autostart'](home)==model.launcher(home)==(not disabled),
                    'desktop autostart')
        require(env['entry']().splitlines()[-1]=='Exec='+model.EXEC+' --show','show command')
        p.write_bytes(p.read_bytes()+b'Hidden=true\nHidden=false\n')
        try:env['autostart'](home)
        except ValueError:pass
        else:raise ValueError('conflicting desktop fields')
        controller=Mock()
        ui=Mock(dialog=None)
        ui.popup.side_effect=lambda:operations.append(['popup'])
        tray=NS(view=ui,enqueue=Mock())
        env['__init__'](tray,home,Mock(),lambda *args:controller)
        require(icon.set_visible.call_args.args==(True,) and set(callbacks)=={'activate','popup-menu'},'icon')
        callbacks['activate'](icon)
        callbacks['popup-menu'](icon,3,0)
        env['diagnostics'](view)
        for name in ['Обновить адрес DHCP','Проверить интернет','Сохранить отчёт',
                     'Сохранить отчёт с активными проверками','Открыть папку отчётов']:
            buttons[name]()
        require(len(buttons)==5,'diagnostics controls')
        tray.reporting=True
        env['reported'](tray,'fixture')
        require(not tray.reporting and ui.result.set_text.call_args.args==('fixture',),'report callback')
        env['quit'](tray)
        env['quit'](tray)
        env['reported'](tray,'late')
        require(ui.result.set_text.call_count==1 and [c[0] for c in controller.method_calls]==['close']
                and icon.set_visible.call_args.args==(False,),'repeated exit or radio action')
        require(operations==[['popup'],['popup'],['request','renew'],['request','check'],
                ['report',False],['report',True],['folder'],['exit']],'UI calls')
    tips=[]
    for freq,name in [(2437,'2,4 ГГц'),(5180,'5 ГГц')]:
        for label,title in [('internet','Интернет доступен'),('dns_down','DNS недоступен')]:
            data=dict(present=True,ready=True,net=['fixture'],signal=4,freq=freq)
            tip=env['tooltip'](data,'status',dict(state=label))
            require(all(t in tip for t in (name,title,'fixture','Сигнал: очень хороший')),'tooltip')
            tips.append(tip)
    for width,height in [(1920,1200),(1024,768)]:
        for x in [0,width-24]:
            for y in [0,height-24]:
                a,b=env['position']((0,0,width,height),(x,y,24,24),390,692)
                require(0<=a<=width-390 and 0<=b<=height-692,'popup outside desktop')
    return dict(ref=REF,scope='selected UI functions with mock collaborators only',autostart=['hidden','enabled','conflict rejected'],
                operations=operations,tooltips=tips,position_cases=8,hardware='NOT TESTED')


if __name__=='__main__':
    import sys,json
    print(json.dumps(exercise(Path(sys.argv[1])),indent=2,ensure_ascii=False))
