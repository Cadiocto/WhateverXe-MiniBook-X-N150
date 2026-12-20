"""Reconcile private loaded DDX modules, symbol versions and VM package owners."""
from pathlib import Path
import sys,json,re,struct
from collections import Counter
import desktop12 as d
from git11 import sha,read,require


def imports(ev,module):
    exports={}
    for path in [ev/'server-exports',*sorted(ev.glob('ddx-*.txt'))]:
        for line in path.read_text().splitlines():
            parts=line.split()
            if len(parts)!=3:continue
            sym=parts[-1]
            exports.setdefault(sym.replace('@@','@'),set()).add(path.name)
            if '@@' in sym:exports.setdefault(sym.split('@@')[0],set()).add(path.name)
    symbols=[p[1] for p in (l.split() for l in (ev/(module+'-imports')).read_text().splitlines())
             if len(p)==2 and p[0]=='U']
    require(symbols and all(n in exports for n in symbols),'missing import '+str(set(symbols)-exports.keys()))
    raw=(ev/module).read_bytes()
    require(raw[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',raw,18)==(62,),'amd64 ELF')
    ph=struct.unpack_from('<Q',raw,32)[0]
    size,n=struct.unpack_from('<HH',raw,54)
    types=[struct.unpack_from('<I',raw,ph+size*i)[0] for i in range(n)]
    require(1 in types and 2 in types,'load and dynamic headers')
    return dict(required=len(symbols),providers=Counter(','.join(sorted(exports[s])) for s in symbols),
                errno=[s for s in symbols if 'errno' in s],relro=0x6474e552 in types)


def check(k,ev):
    vm=read(k/'providers12.json')
    target=read(d.GPU/'evidence/run011/N02-native.json')['system_dependencies']
    require(vm['rc']==0 and set(vm['files'])==set(target) and len(target)==65,'N02 dependency set')
    require(sha(k/'packages-before.txt')==sha(ev/'packages-before.txt')==vm['packages'] and
            sha(k/'vm-image.sha256')==sha(ev/'vm-image.sha256'),'VM identity')
    packages={l.split('@')[0].split('/',3)[-1]:l.split()[0] for l in (ev/'packages-before.txt').read_text().splitlines()}
    owners={}
    files={}
    for path,row in vm['files'].items():
        owner,=row['owners']
        owners[owner]=packages[owner]
        require(row['bytes']>0 and re.fullmatch('[a-f0-9]{64}',row['sha256']),'digest')
        require(files.setdefault(row['file'],row['sha256'])==row['sha256'],'alias')
    sessions=[]
    report=read(ev/'desktop11.json')
    for i,rec in enumerate(report['runs'],1):
        require(rec['uid']>0 and rec['bind_now'] is True and rec['server_rc']==rec['rc']==0 and
                rec['cleanup']=='PASS' and rec['group_before_cleanup']==rec['remaining']==[],'session')
        log=(ev/f'desk-{i}-Xorg.log').read_text(errors='replace')
        require('FontPath set to:\n\tbuilt-ins' in log,'private fonts')
        require(all(m['sha256']==rec['bindings'][p] for p,m in report['modules'].items()),'loaded modules')
        observed={}
        for name,bindings in [('server',rec['bindings']),('reference',rec['reference']['bindings']),
                              ('candidate',rec['candidate']['bindings']),('desktop',read(ev/'desktop-libs.json'))]:
            shared=files.keys()&bindings.keys()
            require(shared and all(files[x]==bindings[x] for x in shared),'foreign dependencies')
            if name=='desktop':
                text=(ev/f'desk-{i}.log').read_text().splitlines()
                for lib in ('libGL.so.','libdrm.so.','libgallium-'):
                    libpath,={x for x in text if x.startswith('/') and Path(x).name.startswith(lib)}
                    require(libpath.startswith(str(d.P/'lib')+'/') and
                            bindings[libpath] in report['gl'].values(),'desktop '+lib)
            observed[name]=len(shared)
        sessions.append(dict(pid=rec['server'],uid=rec['uid'],matched=observed))
    require(len({s['pid'] for s in sessions})==len(sessions)==2,'distinct Xorg')
    link=read(ev/'link12.json')
    require([x['args'] for x in link]==[[],['-Wl,-z,now'],['-Wl,-z,now,-z,relro']],'link options')
    return dict(stage=read(ev/'request.json')['stage'],sessions=sessions,paths=len(target),
                owners=owners,font_files={k:len(v) for k,v in vm['fonts'].items()},
                ddx={n:imports(ev,n) for n in ('mouse_drv.so','kbd_drv.so')},
                link=[dict(rc=x['rc'],relro=x.get('gnu_relro'),args=x['args']) for x in link],
                hardware='NOT TESTED')


if __name__=='__main__':print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
