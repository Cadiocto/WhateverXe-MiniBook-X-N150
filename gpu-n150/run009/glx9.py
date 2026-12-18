"""Reconcile GLX module imports with Xorg exports, the Mesa generator and OI versions."""
from pathlib import Path
import hashlib,json,re,subprocess as sp,sys
from collections import Counter
import inspect9
from contract import require,GPU
from desktop import read
DATA=GPU/'evidence/run009/glx-source.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def imports(ev):
    row,log=read(ev,'server9')
    cmd,=[a for a in row['commands'] if a[1:3]==['-D','--undefined-only']]
    require(Path(cmd[-1]).name=='libglx.so','GLX target')
    body=log.split(' $ '+repr(cmd)+'\n')[1].split('\n/var/tmp/',1)[0]
    pairs=re.findall(r'^ +U (\w+)(?:@(\S+))?$',body,re.M)
    require(len(pairs)==len(set(k for k,_ in pairs))==404,'strong imports')
    server=inspect9.glx(ev,inspect9.load(ev/'r8-trials.json'))
    require('libGL.so.1' in server['elf']['needed'],'libGL dependency')
    x=set(server['xorg_provides'])
    gl={n for n,version in pairs if n not in x and not version and re.fullmatch('gl[A-Z]\\w*',n)}
    system={n:v for n,v in pairs if n not in gl|x}
    require(len(x)==63 and len(gl)==310 and len(system)==31 and
            all(re.fullmatch(r'(?:SUNW(?:private)?|ILLUMOS)_[0-9.]+',v) for v in system.values()),
            'GLX import partition')
    require({'glxServer','LoaderSymbol'}<=x and 'glXGetProcAddressARB' in gl,'GLX boundaries')
    mesa=read(ev,'mesa')[1]
    require(all(t in mesa for t in ('Generating src/mesa/glapi/glapi/gen/glapi_mapi_tmp.h',
              'libglapi_bridge.a.p/libgl_public.c.o','glx.a.p/glxcmds.c.o')),'generator inputs')
    link,=[s for s in (ev/'r9-links.txt').read_text().splitlines() if ' -o src/glx/libGL.so' in s]
    require('libglapi_bridge.a' in link and 'libgallium-26.2.7.so' in link,'GL bridge')
    return sorted(x),sorted(gl),system


def generate(src,ev):
    _,gl,_=imports(ev)
    folder=src/'src/mesa/glapi/glapi/gen'
    recipe=folder/'meson.build'
    sym=src/'src/glx/libgl-symbols.txt'
    xml=folder/'gl_and_es_API.xml'
    script=folder/'../../mapi_abi.py'
    command=src/'src/glx/glxcmds.c'
    require("'--printer', 'glapi', '--gl_symbols', '@INPUT2@', '@INPUT1@'" in recipe.read_text(),
            'generator recipe')
    raw=sp.check_output([sys.executable,'-B','../../mapi_abi.py','--printer','glapi',
        '--gl_symbols','../../../../glx/libgl-symbols.txt',xml.name],cwd=folder)
    text=raw.decode()
    public=set(sym.read_text().split())
    cc=text.split('#ifdef MAPI_TMP_PUBLIC_ENTRIES_NO_HIDDEN')[1].split('#endif')[0]
    declared=set(re.findall(r'GLAPIENTRY (gl\w+)\(',cc))
    assembly=text.split('#ifdef MAPI_TMP_STUB_ASM_GCC_NO_HIDDEN')[1]
    stubs=set(re.findall(r'STUB_ASM_ENTRY\("(\w+)"\)',assembly))
    aliases=dict(re.findall(r'\.set ""(gl\w+)"", ""(gl\w+)""',assembly))
    needed=set(gl)-{'glXGetProcAddressARB'}
    require(set(gl)<=public and needed<=declared and
            '_GLX_PUBLIC void (*glXGetProcAddressARB(' in command.read_text(),'API names')
    resolved={name:aliases[name] for name in sorted(needed-stubs)}
    require(len(resolved)==13 and set(resolved.values())<=stubs,'assembly aliases')
    return dict(imports=gl,aliases=resolved,functions=len(needed),direct=len(needed&stubs),
                proc_address='src/glx/glxcmds.c',header=hashlib.sha256(raw).hexdigest(),
                files={str(f.resolve().relative_to(src.resolve())):sha(f)
                       for f in (recipe,sym,xml,script,command)})


def verify(ev):
    x,gl,system=imports(ev)
    source=json.loads(DATA.read_text())
    require(gl==source['imports'] and set(source['aliases'])<=set(gl),'GL set')
    return dict(xorg=x,gl=len(gl),system=system,versions=dict(Counter(system.values())),
                reference=sha(DATA),module_loaded='NOT TESTED')


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    print(json.dumps(generate(*args) if len(args)==2 else verify(*args),indent=2,sort_keys=True))
