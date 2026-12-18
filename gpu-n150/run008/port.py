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
    import va_port
    va_port.apply(source,log,edit)
    media_sunos(source,log)
    media_link(source,log)
    import media_s09
    media_s09.apply(source,log,edit)
    import media_s10
    media_s10.apply(source,log,edit)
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
        if name=='i915_drm.h':
            import pat
            original=path.read_bytes()
            data=pat.compose(data,original)
            log.write('PRIVATE i915_drm.h '+pat.GFX+' -> '+pat.sha(data)+'\n')
            log.writelines(difflib.unified_diff((include/'drm'/name).read_text().splitlines(True),
                           data.decode().splitlines(True),fromfile='gfx/'+name,tofile='private/'+name))
        path.write_bytes(data)


def exact(trial,folder,patch,strip):
    trial.run(folder,'/usr/gnu/bin/patch','--batch','--forward','--fuzz=0',
              '-p'+str(strip),'-i',patch)


def mesa(trial,src):
    rgtc(src/'src/util/format/u_format_rgtc.c',trial.log)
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
        if p.name.startswith(('02-','09-','10-','30-','33-patch-','37-preserve-')):
            exact(trial,src,p,1)
        elif p.name=='16-dixmods-deps.patch':
            dixmods(src,p,trial.log)
        elif p.name=='22-record-regset.patch':
            path = src/'record/record.c'
            anchor = 'enum { REQ,'
            edit(path,[(anchor,'#ifdef __sun\n#undef ERR\n#endif\n'+anchor)],trial.log)
        else:
            print('not in isolated server profile',p.name,file=trial.log)


def rgtc(path, log):
    # illumos int8_t aliases plain char. The codec API requires signed char
    # arrays. Preserve all arithmetic, dimensions and unsigned codecs.
    raw=path.read_bytes()
    blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if blob!='49c37b4fb965872d1e6b80442b7fa7849c39278c':
        raise ValueError('unreviewed RGTC source '+blob)
    old=raw.decode()
    dst='      int8_t *dst = (int8_t *)dst_row;'
    if old.count(dst)!=2:
        raise ValueError('RGTC destination count')
    result=old.replace(dst,'      signed char *dst = (signed char *)dst_row;')
    for name in ('tmp','tmp_r','tmp_g'):
        decl='         int8_t '+name+'[4][4];'
        if result.count(decl)!=1:
            raise ValueError('RGTC declaration '+name)
        result=result.replace(decl,decl.replace('int8_t','signed char'))
    edit(path,[(old,result)],log)


def dixmods(src,patch,log):
    # 16's configure.ac part presupposes 07's dtlogin integration.
    # Preserve the SDK preprocessing change and use a direct -lm for the server.
    before,after=[l[1:] for l in patch.read_text().splitlines() if
                  l.startswith(('-\t$(AM_V_GEN)CPP=', '+\t$(AM_V_GEN)CPP='))]
    if not after.startswith(before+' -I/usr/include '):
        raise ValueError('unreviewed sdksyms rule')
    edit(src/'hw/xfree86/Makefile.am',[(before,after)],log)
    libs='XSERVER_SYS_LIBS="${XSERVERLIBS_LIBS} ${SYS_LIBS} ${LIBS}"'
    edit(src/'configure.ac',[(libs,libs[:-1]+' -lm"')],log)


def media_sunos(src,log):
    # The _MOS_SPECIFIC_RESOURCE selected for this OS has no WDDM residency
    # member. Keep complete surface initialization and all common checks.
    mmc=src/'media_softlet/agnostic/common/shared/mmc/media_mem_decompression_next.cpp'
    cm=src/'media_driver/linux/common/cm/hal/cm_innerdef_os.h'
    for path,sha in ((mmc,'1e60663a9e47b9b4880075c0da63d04bb53827ef654a6574e84aee491ec718e9'),
                     (cm,'6edf737d30b72eab307dae27e1fb66e87cd82b0598e727856ed7d5de7102541c')):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
            raise ValueError('unreviewed OS adapter '+path.name)
    source=mmc.read_text()
    guard='#if !defined(LINUX) && !defined(ANDROID) && !EMUL && !_VULKAN'
    if source.count(guard)!=3 or source.count('sizeof(SResidencyInfo)')!=3:
        raise ValueError('residency count')
    edit(mmc,[(source,source.replace(guard,guard+' && !defined(__sun)'))],log)
    edit(cm,[('#include <sys/syscall.h>',
              '#ifdef __sun\n#include <sys/lwp.h>\n#else\n#include <sys/syscall.h>\n#endif'),
             ('#define CmGetCurThreadId()  syscall(SYS_gettid)',
              '#ifdef __sun\n#define CmGetCurThreadId()  _lwp_self()\n#else\n'
              '#define CmGetCurThreadId()  syscall(SYS_gettid)\n#endif')],log)


def media_link(src,log):
    # The native ELF linker has -z record, now, defs and text. Check the
    # actual linker for RELRO rather than claiming support based on its name.
    for folder in ('media_driver','media_softlet'):
        top=src/folder/'media_top_cmake.cmake'
        line='set(MEDIA_LINK_FLAGS "-Wl,--no-as-needed -Wl,--gc-sections -z relro -z now -fPIC")'
        edit(top,[(line,'''if(CMAKE_SYSTEM_NAME STREQUAL "SunOS")
    include(CheckCXXSourceCompiles)
    set(CMAKE_REQUIRED_LINK_OPTIONS "-Wl,-z,fatal-warnings,-z,relro")
    check_cxx_source_compiles("int main() {return 0;}" OI_LINKER_RELRO)
    unset(CMAKE_REQUIRED_LINK_OPTIONS)
    set(MEDIA_LINK_FLAGS "-Wl,-z,record,-z,defs,-z,text,-z,now -fPIC")
    if(OI_LINKER_RELRO)
        string(APPEND MEDIA_LINK_FLAGS " -Wl,-z,relro")
    endif()
else()
    '''+line+'''
endif()''')],log)
        flags=src/folder/'cmake/linux/media_compile_flags_linux.cmake'
        old=flags.read_text()
        new=old
        for opt in ('-Wl,--gc-sections','-Wl,--no-as-needed'):
            if old.count(opt)!=2:
                raise ValueError('link options changed')
            new=new.replace(opt,'')
        edit(flags,[(old,new)],log)
