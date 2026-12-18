"""Compile-time interface check and compile/link inventory. Never run linked probes."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
HEADERS = {
    'sunddi.h':'07b878ab66b9422e8d45a8e179b5176156fc783c9ebe27e6dfceba4b9362a694',
    'dditypes.h':'eb5fc867a64241a0c278ec8e9bb15b5dd876187ea2d16b60e9ba4f3444422047'
}
PROBES = {
    'libdrm': ('xf86drm.h','drmGetVersion'),
    'libdrm_intel': ('intel_bufmgr.h','drm_intel_bufmgr_gem_init'),
    'gbm': ('gbm.h','gbm_create_device'),
    'egl': ('EGL/egl.h','eglInitialize'),
    'gl': ('GL/gl.h','glGetString'),
    'glx': ('GL/glx.h','glXQueryVersion'),
    'epoxy': ('epoxy/gl.h','epoxy_gl_version'),
    'xcb-dri3': ('xcb/dri3.h','xcb_dri3_query_version'),
    'xcb-present': ('xcb/present.h','xcb_present_query_version'),
    'xshmfence': ('X11/xshmfence.h','xshmfence_alloc_shm'),
    'libva': ('va/va.h','vaQueryConfigProfiles'),
    'libva-drm': ('va/va_drm.h','vaGetDisplayDRM'),
    'libva-x11': ('va/va_x11.h','vaGetDisplay'),
    'xorg-server': None, 'igdgmm': None, 'pciaccess': ('pciaccess.h','pci_system_init')
}


def ddi():
    sdk = Path(os.environ['SYSINC'])
    for name,pin in HEADERS.items():
        if hashlib.sha256((sdk/'sys'/name).read_bytes()).hexdigest()!=pin:
            raise ValueError(name)
    cmd = [os.environ['CC'],'-m64','-D_KERNEL','-D_SYSCALL32','-D__EXTENSIONS__',
           '-std=gnu11','-ffreestanding','-mcmodel=kernel','-mno-red-zone','-fno-pie',
           '-fno-pic','-mno-80387','-mno-mmx','-mno-sse','-mno-sse2','-mno-avx',
           '-nostdinc','-I'+str(sdk),'-fsyntax-only',str(HERE/'ddi.c')]
    sp.run(cmd,check=True)
    neg = sp.run(cmd+['-DRUN006_NEGATIVE'],capture_output=True)
    if neg.returncode==0 or b'static assertion failed' not in neg.stderr or b'ddi_dma_unbind_handle' not in neg.stderr:
        raise ValueError('wrong return type must fail static assertion')
    print('DDI type checks=9 cookie checks=3 wrong_type=refused runtime=NOT_TESTED')


def scan(work):
    env = dict(os.environ, PKG_CONFIG_PATH='/usr/lib/amd64/pkgconfig:/usr/share/pkgconfig',
               PKG_CONFIG_LIBDIR='/usr/lib/amd64/pkgconfig:/usr/share/pkgconfig')
    def pkg(name,*args):
        return sp.run(['pkg-config',*args,name],capture_output=True,text=True,env=env)
    result = {}
    for name,probe in PROBES.items():
        version = pkg(name,'--modversion')
        entry = result[name] = dict(version=version.stdout.strip(),status='NO_PC_MATCH')
        if version.returncode:
            continue
        if not probe:
            entry['status']='METADATA_ONLY'
            continue
        header,symbol = probe
        # External relocation forces the symbol to be resolved by the linker.
        code = ('#include <'+header+'>\n__typeof__(&'+symbol+') volatile fn = &'+symbol+
                ';\nint main(void) { return fn == 0; }\n')
        info = pkg(name,'--cflags','--libs')
        if info.returncode:
            entry['status']='FLAGS_FAILED'
            continue
        entry['flags']=shlex.split(info.stdout)
        cmd = [os.environ['CC'],'-m64','-std=gnu11','-Werror','-x','c','-','-x','none',
               '-o','probe',*entry['flags']]
        run = sp.run(cmd,input=code,text=True,cwd=work,capture_output=True)
        if run.returncode:
            entry.update(status='LINK_FAILED',diagnostic=run.stderr[:1000])
        else:
            entry['status']='LINKED'
            entry['needed']=[s.strip() for s in sp.check_output(
                ['elfdump','-d','probe'],cwd=work,text=True).splitlines() if 'NEEDED' in s]
            (work/'probe').unlink()
    return result


if __name__=='__main__':
    if sys.argv[1]=='ddi':
        ddi()
    elif sys.argv[1]=='stack':
        with tempfile.TemporaryDirectory() as work:
            data = scan(Path(work))
        Path(sys.argv[2]).write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
        print('Stack inventory',len(data),'runtime=NOT_TESTED')
    else:
        raise ValueError('mode')
