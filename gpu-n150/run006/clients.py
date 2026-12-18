"""Additional R6 userland clients. Same VM, no package or system header changes."""
from pathlib import Path
import hashlib
import json
import os
import subprocess as sp
import sys
import tempfile

PINS = {
    'drm/drm.h':'f175c47093d0d35ed7503c8d9fdd18ca50d30adbed5b6b7385f4138a0872fb7b',
    'drm/drm_mode.h':'ba4406e21cd3071abc61a17caa8d35705ebffdaa32743d57ee4ece658e8f2f1d',
    'xf86drm.h':'7e9a2f9d2b788518da038d551f86e562c9a528e91739ee41ee739c3dceedc2b2',
    'xf86drmMode.h':'ed725f2c29814ea1f52028d4be317f8905c4380395bfb2cd848dff43968c9497',
    'GL/glx.h':'7b3f328f47fb4b3448bbcc41f8559413a147b787164643d9e3d636eab975ef21'
}
CLIENTS = {
    'drm': ('libdrm','xf86drm.h','drmGetVersion','libdrm.so.2'),
    'kms': ('libdrm','xf86drmMode.h','drmModeGetResources','libdrm.so.2'),
    'glx': ('gl','GL/glx.h','glXQueryVersion','libGL.so.1')
}


def check(condition,label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(result, stock):
    check(result['pins']==PINS and result['executed'] is False,'SDK provenance')
    check(set(result['clients'])==set(CLIENTS),'clients')
    check(stock['libdrm']['status']=='LINK_FAILED' and
          'drm.h: No such file or directory' in stock['libdrm']['diagnostic'] and
          stock['glx']['status']=='NO_PC_MATCH','stock controls')
    for key,(pc,header,symbol,soname) in CLIENTS.items():
        row = result['clients'][key]
        check(row['source']==pc and row['symbol']==symbol and row['header']==header,key)
        check(row['stock_flags']==stock[pc]['flags'] and row['extra_include']==
              ('sdk/drm' if pc=='libdrm' else None),key+' flags')
        check(soname in row['needed'] and row['undefined_symbol']==symbol,key+' linkage')
        check(row['rc']==0,key+' compile')
    check(result['system_pair']['drm.h'] is False and
          type(result['system_pair']['drm_mode.h']) is bool and
          set(result['system_pair'])=={'drm.h','drm_mode.h'},'base image')


def build(sdk,stock,work,path):
    for name,pin in PINS.items():
        check(digest(sdk/name)==pin,name)
    present = {name:(Path('/usr/include/drm')/name).is_file()
               for name in ('drm.h','drm_mode.h')}
    result = dict(pins=PINS,system_pair=present,executed=False,clients={})
    for key,(pc,header,symbol,soname) in CLIENTS.items():
        # Keep the original flags. For DRM only, prefer the staged header pair.
        extra = ['-I'+str(sdk/'drm')] if pc=='libdrm' else []
        flags = stock[pc]['flags']
        src = ('#include <'+header+'>\n__typeof__(&'+symbol+') volatile fn = &'+symbol+
               ';\nint main(void) { return fn == 0; }\n')
        cmd = [os.environ['CC'],'-m64','-std=gnu11','-Werror',*extra,
               '-x','c','-','-x','none','-o',key,*flags]
        proc = sp.run(cmd,input=src,text=True,cwd=work,capture_output=True)
        record = dict(header=header,symbol=symbol,source=pc,stock_flags=flags,
                      extra_include='sdk/drm' if extra else None,rc=proc.returncode)
        result['clients'][key] = record
        if proc.returncode:
            record['diagnostic']=proc.stderr[:2000]
            print(key,record['diagnostic'])
        else:
            dyn = sp.check_output(['elfdump','-d',key],cwd=work,text=True)
            record['needed']=[s.split()[-1] for s in dyn.splitlines() if 'NEEDED' in s]
            syms = sp.check_output(['/usr/gnu/bin/nm','-D','-u',key],cwd=work,text=True)
            record['undefined_symbol']=next((s.split()[-1].split('@')[0] for s in
                syms.splitlines() if s.split() and s.split()[-1].split('@')[0]==symbol),None)
            print(key,record['needed'],record['undefined_symbol'])
    path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    validate(result,stock)
    print('staged DRM, modesetting and GLX clients passed; runtime=NOT_TESTED')


if __name__=='__main__':
    folder = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as work:
        build(Path(os.environ['SYSINC']),json.loads((folder/'stack.json').read_text()),
              Path(work),folder/'clients.json')
