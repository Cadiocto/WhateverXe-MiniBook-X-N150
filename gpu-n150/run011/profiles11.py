"""Two disjoint user-space profiles. No launcher, automatic registration or installation."""
from pathlib import Path
import hashlib,json,os,re,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'run009'))
import contract as c,relocate,module9
from contract import require

HISTORICAL=Path('/opt/oi-intel-n150/11')
TARGET=HISTORICAL/'amd64/graphics-x11'
NATIVE=tuple(name for name in c.RUNTIME if name!='lib/joint9.so')
INPUT='lib/xorg/modules/input/'
DDX={'mouse_drv.so':('XINPUT','X.Org XInput driver',[1,9,5]),
     'kbd_drv.so':('XINPUT','X.Org XInput driver',[1,9,0])}
LIMIT='К УСТАНОВКЕ НЕ ДОПУЩЕН'
XKB='share/X11/xkb/'
DATA='lib/xorg/protocol.txt'
CONFIG={'XKB_BASE_DIRECTORY':'share/X11/xkb','XKB_BIN_DIRECTORY':'bin',
        'XKM_OUTPUT_DIR':'var/xkb','DEFAULT_MODULE_PATH':'lib/xorg/modules','DRI_DRIVER_PATH':'lib/dri'}

def environment(root):
    return dict(PATH=str(root/'bin')+':/usr/bin:/usr/sbin',LC_ALL='C',
                LIBGL_DRIVERS_PATH=str(root/'lib/dri'),LIBVA_DRIVERS_PATH=str(root/'lib/dri'),
                GBM_BACKENDS_PATH=str(root/'lib/gbm'))

def policy(names,env,defaults,abi,target=TARGET):
    names=set(names)
    require(set(NATIVE)|{DATA,XKB+'rules/evdev',XKB+'symbols/us',XKB+'symbols/ru'}<=names,'native files')
    for n in names:
        require(not Path(n).is_absolute() and '..' not in Path(n).parts and Path(n).as_posix()==n and
                (n in NATIVE or n==DATA or n in [INPUT+k for k in DDX] or
                 (n.startswith(XKB) and not n.endswith(('.conf','.so','.sh')))),'unexpected file '+n)
    require(env==environment(target),'native environment')
    require(defaults=={k:str(target/v) for k,v in CONFIG.items()},'native defaults')
    require(set(abi)=={Path(n).name for n in names if n.startswith('lib/xorg/modules/')},'modules')
    for name,row in abi.items():
        kind,_,version={**module9.VERSIONS,**DDX}[name]
        require(row['current']==12101025 and row['kind']==kind and row['version']==version and
                row['abi']==c.ABI[kind],'module ABI '+name)


def dependencies(name,row,root):
    require(all(v in row['elf'] for v in ('ELFCLASS64','ELFDATA2LSB','EM_AMD64')),name+' ELF')
    def tags(t):
        return re.findall(r'\]\s+'+t+r'\s+\S+\s+(\S+)',row['dynamic'])
    paths=tags('RUNPATH')
    require(paths==[relocate.runpath(name)] and tags('RPATH') in [[],paths],name+' RUNPATH')
    needed=tags('NEEDED')
    require(not any('/' in x for x in needed) and 'TEXTREL' not in row['dynamic'],name+' NEEDED')
    if not name.startswith(INPUT):
        require(needed and tags('SONAME')==([] if name.startswith('bin/') else
               ['libdril_dri.so' if name.endswith('iris_dri.so') else Path(name).name]),name+' SONAME')
    text=row['ldd']['text']
    require(row['ldd']['rc']==0 and 'not found' not in text.lower(),name+' ldd')
    found={}
    for key,p in re.findall(r'^\s*(\S+)\s+=>\s+(\S+)',text,re.M):
        actual=os.path.normpath(p)
        if key in relocate.PRIVATE:
            require(actual==str(root/relocate.PRIVATE[key]),name+' wrong '+key)
        else:
            require(actual.startswith(('/usr/','/lib/')) and not re.match(
                r'lib(?:drm|gbm|GL(?:X)?|EGL|gallium|va|igdgmm)[.-]',key),name+' foreign '+key)
        found[key]=actual
    require(set(needed)<=set(found),name+' dependencies')
    return dict(needed=needed,resolution=found,runpath=paths,soname=tags('SONAME'))


def order(names,result,root):
    require(result['rc']==0,'load and close')
    lib=str(root/'lib')
    opened=[]
    symbols={}
    for line in result['text'].splitlines():
        if line.startswith('OPEN\t'):opened.append(line.split('\t')[1])
        if line.startswith('SYMBOL\t'):
            _,target,func,source=line.split('\t')
            require((target,func) not in symbols,'duplicate')
            symbols[target,func]=os.path.normpath(source)
    require(opened==[lib+'/'+n for n in names],'libraries')
    require([line.split('\t')[1] for line in result['text'].splitlines() if line.startswith('CLOSE\t')]==opened[::-1],'reverse close')
    expected={}
    for name in names:
        for symbol in c.API[name]:
            provider='libdrm.so.2' if name.endswith('iHD_drv_video.so') and symbol in (
                'drmIoctl','drmGetDevice2') else name
            expected[lib+'/'+name,symbol]=lib+'/'+provider
    require(symbols==expected,'provider or missing symbol')
    return len(symbols)


def validate(r,*,target=TARGET):
    policy(r['files'],r['env'],r['defaults'],r['abi'],target)
    root=c.ROOT/'target11'
    require(r['limit']==LIMIT and r['moved']==str(root) and r['build_hidden'] is True,'staging')
    required=set(NATIVE)|{INPUT+k for k in DDX if INPUT+k in r['files']}
    require(set(r['objects'])==required,'ELF set')
    for n,row in r['objects'].items():
        require(dependencies(n,row,root)==r['files'][n]['dynamic'],'ELF mapping')
        if n.startswith('lib/xorg/modules/'):
            require(r['abi'][Path(n).name]['sha256']==r['files'][n]['sha256'],'module identity')
    return {k:order([n for n in seq if n!='joint9.so'],r['load'][k],root)
            for k,seq in relocate.ORDERS.items()}
