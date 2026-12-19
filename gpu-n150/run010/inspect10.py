"""Recompute the original controls plus the evidence of two complete private sessions."""
import json, os, re, sys
from pathlib import Path
import build10 as b, server10
import session10 as s
import full10, inspect9, relocate, contract as c
from full10 import check, sha
from relocate import MOVED as M
FILE='r10-review.json'


def loaded(text,required):
    paths={Path(os.path.normpath(v.strip())) for v in text.splitlines()[1:] if v.strip()}
    external=[]
    for p in paths:
        check(p.is_absolute(),'pldd '+str(p))
        if p.is_relative_to(M):
            check(str(p.relative_to(M)) in c.RUNTIME+s.EXTRA,'unlisted '+str(p))
            continue
        check(str(p).startswith(('/lib/','/usr/lib/','/usr/gcc/14/lib/','/usr/clang/21/lib/','/platform/'))
              and not re.match(r'lib(?:drm|gbm|GL(?:X)?|EGL|gallium|va|Xfont2|xkbfile|fontenc|xcvt|xcb-errors|igdgmm|SPIRV-Tools)[.-]',p.name)
              and not p.name.endswith(('_drv.so','_dri.so','_drv_video.so'))
              and '/xorg/modules/' not in str(p),'foreign library '+str(p))
        external.append(str(p))
    for k in required: check(M/k in paths,'not loaded '+k)
    return dict(system=sorted(external),private=sorted(str(p.relative_to(M)) for p in paths if p.is_relative_to(M)))


def client(text,uid,legacy=False):
    check('SERVER 12101025 uid='+str(uid)+'\n' in text and uid>0,'nonroot client')
    ext={k:int(v) for k,v in re.findall(r'^EXT (\S+) ([01])$',text,re.M)}
    check(all(ext.get(n)==1 for n in ('GLX','Present','Composite','RANDR','XKEYBOARD','XTEST'))
          and 'DRI3' in ext,'extensions')
    check('INPUT shift caps groups PASS' in text and
          re.search(r'XKB AC01 groups=2 types=[1-9]\d* interpretations=[1-9]\d*',text) and
          'RULES evdev pc105 us,ru grp:alt_shift_toggle' in text,'XKB')
    events=re.findall(r'^KEY code=38 state=0x[0-9a-f]+ group=(\d+) symbol=(\S+)$',text,re.M)
    expected=list(zip('000010',['a','A','A','a','Cyrillic_ef','a']))
    if not legacy:
        check('XKB live map names compat PASS' in text and 'DIAGNOSTIC' not in text,'live map')
        expected+=list(zip('110',['Cyrillic_ef','Cyrillic_EF','a']))
        check(re.findall(r'^ALT_SHIFT .+$',text,re.M)==[
              'ALT_SHIFT group=1 locked=1 mods=0x0','ALT_SHIFT group=0 locked=0 mods=0x0'],'chord')
    check(events==expected,'events')
    glx,=re.findall(r'^GLX version=(1\.[34] server=.+ vendor=.+)$',text,re.M)
    renderer,=re.findall(r'^RENDERER=(softpipe.*)$',text,re.M)
    check('direct=1' in renderer and text.endswith('XGetImage magenta PASS\nRGB 255 0 255 PASS\nCLOSE PASS\n'),'draw and close')
    return dict(glx=glx,renderer=renderer,extensions=ext,events=len(events))


def one(ev,i,r,legacy=False):
    tag='r10-%d-'%i
    def read(n): return (ev/(tag+n)).read_text(errors='replace')
    uid=r['uid']
    check(r['ready']=='910' and read('ready')=='910\n' and r['client_rc']==r['server_rc']==0 and
          r['args'][:2]==[str(M/'bin/Xorg'),':910'] and '-ac' not in r['args'] and
          all(r['args'][r['args'].index(k)+1]==v for k,v in
              [('-seat','run010'),('-auth',str(s.AUTH)),('-nolisten','tcp'),('-config',str(M/'virtual.conf')),
               ('-configdir',str(M/'conf.d'))]),'private server')
    expected=s.arguments(r['args'][3])
    check(r['args'][3].isdecimal() and int(r['args'][3])>2 and
          r['args']==(expected[:-2] if legacy else expected),'full server arguments')
    for key in ('server','client'):
        text=read(key+'.uid')
        server10.credentials(text,r[key],uid)
        first=read(key+'.libs').splitlines()[0].split()
        exe='bin/Xorg' if key=='server' else 'bin/client10'
        check(first[:2]==[str(r[key])+':',str(M/exe)],'pldd process')
    log=read('Xorg.log')
    check('Failed to open protocol names file' not in log and
          'Unable to locate/open config directory' not in log,'server config')
    for word in ('X.Org X Server 1.21.1.25','GLX: Initialized DRISWRAST GL provider',
                 'ABI class: X.Org Video Driver, version 25.2',
                 'ABI class: X.Org XInput driver, version 24.4',
                 'ABI class: X.Org Server Extension, version 10.0',
                 'Server terminated successfully'):
        check(word in log,word)
    server10.local_descriptors(read('server.files'))
    server10.module_path(log,M/'lib/xorg/modules',legacy)
    trace=read('compiler.log').splitlines()
    out=[n for n in trace if n.endswith('.xkm')]
    check(out and all(Path(n).parent==M/'var/xkb' for n in out) and
          trace.count(str(M/'bin/xkbcomp.real'))==trace.count('-R'+str(s.KEYS))==len(out),'XKM destination')
    raw=(ev/(tag+'generated.xkm')).read_bytes()
    server10.keyboard(raw)
    if not legacy:
        server10.active_map(raw,(ev/'r10-full-0.xkm').read_bytes(),len(out),log)
        check(not (ev/(tag+'glx-only.log')).exists(),'separate diagnostic')
    result=client(read('client.log'),uid,legacy)
    core=['lib/libGL.so.1','lib/libgallium-26.2.7.so','lib/libdrm.so.2','lib/dri/swrast_dri.so']
    result['server']=loaded(read('server.libs'),core+['lib/xorg/modules/'+n for n in
                       [*b.VIRTUAL,'extensions/libglx.so','libglamoregl.so']])
    # Mesa 26.2.7 dri_common.c calls driCreateNewScreen3 directly. The
    # Xorg DRISWRAST provider, not the direct GLX client, loads the shim.
    result['client']=loaded(read('client.libs'),core[:-1])
    return result


def audit(ev):
    base=inspect9.audit(ev,session=True)
    check(not base['failed'],'unified '+str(base['failed']))
    priv=b.paths(base['glx']['config'])
    check(inspect9.load(ev/'r10-rules.json')==full10.RULES,'rules')
    check({d['sha256'] for d in inspect9.load(ev/'r10-downloads.json') if 'sha256' in d}==
          {v[1] for v in b.inputs10.PINS.values()},'additional inputs')
    rows=inspect9.load(ev/'r8-trials.json')
    stage=inspect9.load(ev/'request.json')['stage']
    first=stage=='R10-X01'
    legacy=stage in ('R10-X01','R10-X02')
    pin='mesa-X01.json' if first else 'mesa10.json'
    check(rows['mesa']['mesa10']==inspect9.load(c.GPU/'evidence/run010'/pin),'Mesa hashes')
    server10.ledger(ev)
    if not first:
        server10.hosted((ev/'hosted.log').read_text(errors='replace'))
        check(base['warnings']['total']==0,'unexpected compiler warnings in Mesa')
    data=inspect9.load(ev/'r10-session.json')
    check(data['full']==rows['server9']['full10']==full10.pair(ev),'full map')
    check(data['diagnostic']=='PRIVATE_MISSING share/X11/xkb/rules/evdev','missing rule set')
    check(data['old_absent'] and not any(k.startswith('LD_') for k in data['env']),'environment')
    check(data['hashes']=={p.name:sha(p) for p in ev.glob('r10-[12]-*')},'raw hashes')
    check(data['env']==dict(PATH='/usr/bin:/usr/sbin',LC_ALL='C',HOME=str(s.HOME),
          XAUTHORITY=str(s.AUTH),LIBGL_ALWAYS_SOFTWARE='1',GALLIUM_DRIVER='softpipe',
          GBM_BACKENDS_PATH=str(M/'lib/gbm'),LIBGL_DRIVERS_PATH=str(M/'lib/dri'),
          LIBVA_DRIVERS_PATH=str(M/'lib/dri')),'session environment')
    if not legacy:
        check(data['missing_ddx']=='PRIVATE_MISSING lib/xorg/modules/drivers/dummy_drv.so','missing DDX')
    files=data['files']
    check(files['share/X11/xkb/rules/evdev']==full10.RULES['evdev'],'evdev bytes')
    if not first:
        check(files[s.SESSION_FILES[0]]==server10.PROTOCOL,'protocol.txt')
    guard=b.HERE.parent/'run011/xkm11.sh' if stage in ('R11-N01','R11-N02') else b.HERE/'xkm-guard.sh'
    check(set(files)==set(c.RUNTIME+s.EXTRA+([] if first else s.SESSION_FILES)) and files['bin/xkbcomp']==sha(guard)
          and files['virtual.conf']==sha(b.HERE/'virtual.conf')
          and files['lib/dri/iris_dri.so']==files['lib/dri/swrast_dri.so'],'runtime files')
    for name,row in inspect9.load(ev/'r9-runtime.json')['files'].items():
        check(files[name+'.real' if name=='bin/xkbcomp' else name]==row['sha256'],'byte identity '+name)
    for name,(_,kind,_,version) in b.VIRTUAL.items():
        rec=data['abi'][name]
        check(rec['abi']==c.ABI[kind] and rec['kind']==kind and rec['current']==12101025 and
              rec['version']==version and rec['sha256']==files['lib/xorg/modules/'+name],'ABI '+name)
    log=(ev/'r10-session.log').read_text(errors='replace')
    for k,v in [('__assert_c99','SUNWprivate_1.1'),('reallocarray','ILLUMOS_0.23')]:
        check(base['glx_partition']['system'][k]==v and
              any(re.search(r'\b'+k+'@@?'+re.escape(v)+r'$',l) and l in log for l in data['libc']),
              'libc version '+k)
    check(len(data['runs'])==2 and len({r['server'] for r in data['runs']})==2,'restart')
    sessions=[one(ev,i,r,legacy) for i,r in enumerate(data['runs'],1)]
    check((ev/'r10-1-generated.xkm').read_bytes()==(ev/'r10-2-generated.xkm').read_bytes(),'restart XKM')
    check((ev/'packages-before.txt').read_bytes()==(ev/'packages-after.txt').read_bytes()!=b'','packages')
    return dict(scope='SESSION',unified=base,failed=[],paths=priv,abi=data['abi'],full=data['full'],
                sessions=sessions,mate=data['mate'],hardware='NOT TESTED')


def validated(ev,out):
    try:
        summary=audit(ev)
        return (inspect9.load(ev/FILE)==summary==inspect9.load(out/FILE) and
                (ev/FILE).read_bytes()==(out/FILE).read_bytes())
    except inspect9.INVALID:
        return False


if __name__=='__main__':
    ev,out=Path('evidence'),Path('outputs')
    try:
        result=audit(ev)
    except inspect9.INVALID as exc:
        result=dict(failed=['audit'],error=type(exc).__name__+' '+str(exc),hardware='NOT TESTED')
    (ev/FILE).write_text(json.dumps(result,indent=2)+'\n')
    print(result.get('error',result['failed']))
    if result['failed']: sys.exit(1)
    out.mkdir(exist_ok=True)
    (out/FILE).write_bytes((ev/FILE).read_bytes())
