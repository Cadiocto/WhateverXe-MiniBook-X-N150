"""Only for the extracted private build. No system files or installed drivers."""
from pathlib import Path
import difflib
import re
import hashlib

# Keep the original declarations and copyright in Intel sources. Only use
# matching OI UAPI headers, never synthesize Linux include files.
def edit(path, changes, log):
    old = path.read_text()
    new = old
    for before,after in changes:
        if new.count(before)!=1:
            raise ValueError(str(path)+' anchor '+repr(before))
        new = new.replace(before,after)
    if new==old:
        raise ValueError('unchanged '+str(path))
    log.writelines(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
                   fromfile=str(path),tofile=str(path)))
    path.write_text(new)


def media(source, include, log):
    for component in ('media_driver','media_softlet'):
        path = source/component/'cmake/linux/media_compile_flags_linux.cmake'
        edit(path,[(flag+'\n','') for flag in
                   ('    -DLINUX=1','    -DLINUX','        -D__linux__')],log)
    for rel in ('cmrtlib/linux/share/cm_def_os.h',
                'media_softlet/linux/common/os/osservice/mos_utilities_specific.h'):
        edit(source/rel,[('#include <malloc.h>',
             '#include <malloc.h>\n#if defined(__sun)\n#include <stdlib.h>\n#endif')],log)
    dest = source/'media_softlet/linux/common/os/i915/include/uapi'
    for name in ('drm.h','drm_mode.h','drm_fourcc.h','drm_sarea.h','i915_drm.h'):
        path = dest/name
        data = (include/'drm'/name).read_bytes()
        if not path.is_file() or not data:
            raise ValueError(name)
        log.write('UAPI '+name+' '+hashlib.sha256(path.read_bytes()).hexdigest()+
                  ' -> '+hashlib.sha256(data).hexdigest()+'\n')
        path.write_bytes(data)


def exact(trial,folder,patch,strip):
    trial.run(folder,'/usr/gnu/bin/patch','--batch','--forward','--fuzz=0',
              '-p'+str(strip),'-i',patch)


def mesa(trial,src):
    patches = sorted((trial.base/'portmesa/components/x11/mesa/patches').glob('*.patch'))
    if len(patches)!=22:
        raise ValueError('Mesa patch inventory')
    for p in patches:
        if any(s in p.name for s in ('_freedreno_','_nouveau_','_vc4_','_radeonsi_','-amd-')):
            print('non-Iris driver excluded',p.name,file=trial.log)
        elif 'platform__drm' in p.name:
            # Port the diagnostic only. Match all three original statements.
            old = next(x for x in p.read_text().split('@@') if 'gbm_format_get_name(visuals' in x)
            get = lambda sign:'\n'.join(l[1:] for l in old.splitlines() if l.startswith(sign))
            edit(src/'src/egl/drivers/dri2/platform_drm.c',[(get('-'),get('+'))],trial.log)
        elif 'main_context' in p.name:
            edit(src/'src/mesa/main/context.c',[
                ('static void\none_time_fini(void)\n{',
                 '#if defined(HAVE_NOATEXIT)\nstatic void __attribute__((__destructor__))\n'
                 '#else\nstatic void\n#endif\none_time_fini(void)\n{'),
                ('   atexit(one_time_fini);',
                 '#if !defined(HAVE_NOATEXIT)\n   atexit(one_time_fini);\n#endif')],trial.log)
        else:
            exact(trial,src,p,0)


def xorg(trial,src):
    patches = sorted((trial.base/'portx/components/x11/xorg-server/patches').glob('*.patch'))
    if len(patches)!=34:
        raise ValueError('Xorg patch inventory')
    for p in patches:
        # Private amd64 server. Do not patch input devices, login behavior,
        # driver autoselection, or pretend a legacy SIGIO request succeeded.
        if p.name.startswith(('02-','06-','09-','10-','16-','30-','31-','33-patch-','37-preserve-')):
            exact(trial,src,p,1)
        elif p.name=='22-record-regset.patch':
            path = src/'record/record.c'
            anchor = 'enum { REQ,'
            edit(path,[(anchor,'#ifdef __sun\n#undef ERR\n#endif\n'+anchor)],trial.log)
        else:
            print('not in isolated server profile',p.name,file=trial.log)
