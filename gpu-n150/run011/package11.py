"""Derive the two review manifests directly from a verified CI result, offline."""
from pathlib import Path
import csv,hashlib,io,json,re,struct,tarfile
import profiles11 as p,unpack11,tempfile,ddx11
from git11 import sha,read,require
from input11 import SUN

HOLD='К УСТАНОВКЕ НЕ ДОПУЩЕН\nOFFLINE ONLY. Published HOLD. Chuwi NOT TESTED.\n'
VERSION={'libva':'2.22.0','gmm':'22.5.5','media':'24.4.4'}
ROLES={'Xorg':'Сервер X11','xkbcomp':'Компилятор XKB','mouse_drv.so':'Ввод VUID и мышь',
       'kbd_drv.so':'Клавиатура','modesetting_drv.so':'DDX modesetting',
       'libglamoregl.so':'Glamor EGL','libglx.so':'Серверный GLX','libGL.so.1':'Клиент OpenGL и GLX',
       'libEGL.so.1':'EGL','libgbm.so.1':'Буферы GBM','libdrm.so.2':'Интерфейс DRM',
       'libva.so.2':'VA-API','libva-drm.so.2':'VA-API на DRM','libva-x11.so.2':'VA-API для X11',
       'libva-glx.so.2':'VA-API для GLX','libigdgmm.so.12':'Управление графической памятью',
       'iHD_drv_video.so':'Драйвер Intel Media','dri_gbm.so':'Модуль GBM',
       'iris_dri.so':'Модуль Iris','libgallium-26.2.7.so':'Gallium, Iris и программный резерв',
       'libSPIRV-Tools.so':'Обработка SPIR-V','libfontenc.so.1':'Кодировки шрифтов',
       'libXfont2.so.2':'Шрифты X11','libxkbfile.so.1':'Файлы XKB','libxcvt.so.0':'Тайминги CVT',
       'libxcb-errors.so.0':'Сообщения XCB','protocol.txt':'Протокол Xorg'}


def encoded(v):
    return (json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()


def sources(ev):
    raw=read(ev/'component-sources.json')
    deps=read(ev/'r8-inputs.json')
    downloads=read(ev/'r8-downloads.json')+read(ev/'r10-downloads.json')+read(ev/'ddx11.json')
    details={v['url']:v['sha256'] for v in downloads}
    for v in deps.values():
        raw[v['root']]=dict(url=v['url'],sha256=details[v['url']])
    for v in downloads:
        name=v['url'].split('/')[-1].split('.tar.')[0]
        if name.startswith(('xkeyboard-config-','xf86-input-','xf86-video-')):raw[name]=v
    return raw


def elf(b):
    require(b[:6]==b'\x7fELF\x02\x01' and b[18:20]==b'\x3e\x00','amd64')
    offset,=struct.unpack_from('<Q',b,32)
    step,count=struct.unpack_from('<HH',b,54)
    require(0<count<=256 and step==56 and offset+step*count<=len(b),'program headers')
    tags=[]
    markers=set()
    for i in range(count):
        kind,flags,start,_,_,size=struct.unpack_from('<IIQQQQ',b,offset+i*step)
        require(start+size<=len(b),'file extent')
        tags.append(kind)
        if kind==1:
            # Search only mapped bytes. Report path literals separately from runtime resolution.
            for m in re.compile(rb'/var/tmp/oi-gpu[.]native|/relocated9/|virtual[.]conf').finditer(
                    b,start,start+size):
                end=b.find(b'\0',m.end(),min(start+size,m.end()+350))
                value=b[m.start():end if end!=-1 else m.end()+350].decode(errors='replace')
                markers.add(value)
    return dict(pt_gnu_relro=0x6474e552 in tags,build_path_literals=sorted(markers))


def target_elf(b):
    meta=elf(b)
    for value in meta['build_path_literals']:
        require('/components/prefix' not in value and '/relocated9/' not in value and
                'virtual.conf' not in value,'runtime search literal')
    return meta


def desktop(ev):
    index=read(ev/'ips-transfer.json')
    result={}
    for k,row in index['manifests'].items():
        f=ev/'manifests11'/(k+'.p5m')
        require(sha(f)==row['sha256'],'desktop origin')
        text=f.read_text()
        result[k]=dict(**row,license_actions=[l for l in text.splitlines() if l.startswith('license ')],
                        source=[l for l in text.splitlines() if l.startswith('set name=userland.info.git-')])
    return dict(packages=result,files=index['files'],errors=index['errors'],links=index['links'])


def materialize(root,tmp,actions):
    rows=[r for r in actions if r['stage'].startswith('R11-N') and r['run'][3]=='success']
    require(rows,'no qualified tree')
    r=rows[-1]
    ev=tmp/r['stage']/'evidence'
    out=tmp/r['stage']/'outputs'
    native=read(ev/'native11.json')
    vm=read(ev/'r10-session.json')
    require(native['build_hidden'] and native['defaults'] and native['limit']==p.LIMIT,'target')
    p.validate(native)
    require(vm['env'].get('GALLIUM_DRIVER')=='softpipe' and vm['env'].get('LIBGL_ALWAYS_SOFTWARE')=='1'
        and 'virtual.conf' in vm['files'] and all(k in vm['files'] for k in
            ('lib/xorg/modules/input/void_drv.so','lib/xorg/modules/drivers/dummy_drv.so')),'VM profile')
    require(native['files']['bin/Xorg']['sha256']!=vm['files']['bin/Xorg'],'same server')
    if 'vuid_source' in native:require(native['vuid_source']==SUN,'input source')
    container=unpack11.output_zip(r)[0]
    yield 'chuwi/HOLD.txt',HOLD.encode()
    yield 'chuwi/README-RU.md',(HOLD+'\nДерево нативных файлов находится в оригинале Actions '+container+
        ', внутри chuwi11.tar.xz. Комплект предназначен только для распаковки и сравнения.\n\n'+
        'Из корня поставки в частном каталоге Linux `python3 -B gpu-n150/run011/unpack11.py` создаёт рядом новый каталог Chuwi-OFFLINE-*, проверяет обе оболочки, типы, пути и каждую сумму. Файлы извлекаются без права исполнения. Фактические режимы сборки и назначение приведены в profiles/chuwi.json и profiles/chuwi.csv. Пустой var/xkb предусмотрен только как каталог состояния. Никаких записей в системный /opt. Не запускать содержимое, не включать в сеанс.\n').encode()
    yield 'chuwi/'+container,None
    yield 'profiles/vm.json',encoded(dict(stage=r['stage'],build_sha=r['sha'],run=r['id'],
        mode='VM ONLY, inventories and logs',session=vm,runtime=read(ev/'r9-runtime.json'),
        desktop=desktop(ev),mate=[read(ev/('mate11-%d.json'%i)) for i in (1,2)]))
    yield 'profiles/versions.txt',(ev/'packages-after.txt').read_bytes()
    # Report the immutable IPS selection separately from the VM-only resource edits.
    import desktop_sources11
    trials={}
    for attempt in actions:
        name=attempt['stage']
        trial=tmp/name/'evidence'
        if name.startswith('R11-P') and (trial/'x11-downloads.json').exists() and (trial/'ips-transfer.json').exists():
            summary=desktop_sources11.verify(ev,trial)
            if trials:
                require(summary['files']==next(iter(trials.values()))['inputs']['files'],'IPS content drift')
            trials[name]=dict(run=attempt['id'],sha=attempt['sha'],inputs=summary,
                              outcome=read(trial/'status.json')['outcome'],
                              session=read(trial/'desktop11.json') if (trial/'desktop11.json').exists() else None)
            if (trial/'gi-inputs.json').exists() and (trial/'private-links.json').exists():
                trials[name]['private']=desktop_sources11.gi_inputs(tmp/'R11-P09/evidence',trial)
    require({'R11-P06','R11-P08','R11-P09'}<=trials.keys(),'missing desktop attempts')
    yield 'profiles/xvfb.json',encoded(trials)
    target=dict(stage=r['stage'],build_sha=r['sha'],run=r['id'],limit=p.LIMIT,hardware='NOT TESTED',
                prefix=str(p.TARGET),env=native['env'],defaults=native['defaults'],abi=native['abi'],
                blocked=native['blocked'],features=native['features'],notices=native['licenses'],
                container=container,empty_dirs=['var/xkb'],path_edits=native['path_edits'],
                full_xkb=native['full_xkb'],archive=native['archive'],source={},files={},system_dependencies={},resolved=native['resolved'])
    pins=sources(ev)
    for k,notes in native['licenses'].items():
        require(notes and k in pins,'unknown package '+k)
        target['source'][k]=pins[k]
        for name,digest in notes.items():
            f=ev/'licenses11'/k/name
            require(sha(f)==digest and Path(k).name==k and Path(name).name==name,'licence '+k)
            yield 'licenses/'+k+'/'+name,f.read_bytes()
    text=io.StringIO()
    table=csv.writer(text,lineterminator='\n')
    table.writerow(['Путь назначения','Архитектура','Компонент','Версия','Назначение','DT_NEEDED',
                    'Источник','Фиксация источника','Уведомления и лицензии','Байт','SHA-256'])
    symbols={}
    with tarfile.open(out/'chuwi11.tar.xz','r:xz') as t:
        for m in t:
            n=m.name
            require(m.isfile() and n not in target['files'] and not m.mode&0o6000,'format')
            row=native['files'][n].copy()
            b=t.extractfile(m).read()
            require(hashlib.sha256(b).hexdigest()==row['sha256'] and len(b)==row['bytes']==m.size,n)
            k=row['component']
            pin=pins[k]
            row['version']=VERSION.get(k,k.split('-')[-1])
            row['role']='Данные XKB, '+n.split('/')[3] if n.startswith(p.XKB) else ROLES[Path(n).name]
            row['mode']=oct(m.mode)
            row['path']=str(p.TARGET/n)
            if row['arch']=='amd64':
                row.update(target_elf(b))
                if n=='bin/Xorg' or n.startswith(p.INPUT):symbols[n]=ddx11.symbols(b)
                for lib,dest in row['dynamic']['resolution'].items():
                    if dest.startswith(('/usr/','/lib/')):
                        target['system_dependencies'].setdefault(dest,[]).append(n)
            else:require(not b.startswith(b'\x7fELF'),'undeclared ELF')
            target['files'][n]=row
            table.writerow([row['path'],row['arch'],k,row['version'],row['role'],
                ' '.join(row.get('dynamic',{}).get('needed',[])) or 'нет',pin['url'],
                pin.get('sha256') or pin['revision'],'licenses/'+k+'/',m.size,row['sha256']])

    require(set(target['files'])==set(native['files']),'tree contents')
    libs=target['files']['bin/Xorg']['dynamic']['resolution']
    target['ddx_imports']={n:ddx11.compare(n,symbols[p.INPUT+n],symbols['bin/Xorg'],libs)
                           for n in p.DDX}
    yield 'profiles/chuwi.json',encoded(target)
    yield 'profiles/chuwi.csv',text.getvalue().encode()


def write(root,tmp,actions):
    for name,b in materialize(root,tmp,actions):
        if b is None:continue
        f=root/name
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(b)


def check(root,tmp,actions):
    seen=set()
    for name,b in materialize(root,tmp,actions):
        require(name not in seen and (b is None or (root/name).read_bytes()==b),'file '+name)
        seen.add(name)
    actual={str(f.relative_to(root)) for d in ('chuwi','licenses','profiles')
            for f in (root/d).rglob('*') if f.is_file()}
    require(seen==actual,'untracked or missing staging files')
    target=read(root/'profiles/chuwi.json')
    if target['stage']=='R11-N02':
        saved=read(p.HERE.parent/'evidence/run011/N02-native.json')
        compact={k:target[k] for k in saved if k!='files'}
        compact['files']={k:{i:v[i] for i in ('bytes','sha256','arch','component','version')}
                          for k,v in target['files'].items()}
        require(compact==saved,'preserved target inventory')
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        review=unpack11.unpack(root,Path(d))
        require((review/'HOLD.txt').read_bytes()==HOLD.encode(),'HOLD')
    print('Chuwi files',len(target['files']),'system paths',len(target['system_dependencies']),
          'VM separate, installation prohibited',flush=True)
