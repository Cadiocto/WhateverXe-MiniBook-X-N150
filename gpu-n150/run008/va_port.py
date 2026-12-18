"""Private 24.4.4 tree only. The C++ snippets are built, never invoked on devices."""
from pathlib import Path
import hashlib
import json
import re

FILES=json.loads(Path(__file__).with_name('media-files.json').read_text())
TARGETS={Path(p).name for p in FILES if 'interface_next' not in p}
SYSTEM={'xf86drm.c','mos_bufmgr.c','mos_utilities_specific.cpp',
        'mos_os_specific.c','media_libva_interface_next.cpp'}
INDEX={
    'media_perf_profiler.cpp':{'regIndex':3,'index':1},
    'media_perf_profiler_legacy.cpp':{'regIndex':2},
    'codechal_huc_cmd_initializer.cpp':{'i':1},
    'codechal_huc_cmd_initializer_g11.cpp':{'i':1},
    'encode_avc_brc.cpp':{'qp':4},
    'decode_av1_reference_frames_g12.cpp':{'refFrameIdx':1}
}
INFO='''#if defined(__sun)
    // Context metadata only. No fbdev, panel changes or invented fallback size.
    if (!mediaDrvCtx)
        return -1;
    mediaDrvCtx->uiDisplayWidth = 0;
    mediaDrvCtx->uiDisplayHeight = 0;
#if defined(X11_FOUND)
    if (ctx->display_type != VA_DISPLAY_X11 || !ctx->native_dpy)
        return -1;
    Display *display = static_cast<Display *>(ctx->native_dpy);
    const int screen = ctx->x11_screen;
    if (screen < 0 || screen >= ScreenCount(display))
        return -1;
    const int width = DisplayWidth(display, screen);
    const int height = DisplayHeight(display, screen);
    if (width <= 0 || height <= 0)
        return -1;
    mediaDrvCtx->uiDisplayWidth = width;
    mediaDrvCtx->uiDisplayHeight = height;
#else
    return -1;
#endif
#else
'''


def adapt(name,text):
    if name in INDEX:
        for variable,count in INDEX[name].items():
            # Match the signed byte declarations only, including the AV1 -1 sentinel.
            text,n=re.subn(r'\bint8_t '+variable+r'\b','signed char '+variable,text)
            if n!=count:
                raise ValueError('index count '+variable)
    if name=='encode_av1_segmentation.cpp':
        subscript='m_ucScalingIdtoSegID[currRefList->ucScalingIdx]'
        line='m_segmenBufferinUse['+subscript+']--'
        if text.count(line)!=1:
            raise ValueError('segment index')
        text=text.replace(line,'m_segmenBufferinUse[static_cast<int>('+subscript+')]--')
    if name in ('ddi_decode_functions.cpp','media_libva_decoder.cpp','media_libva.cpp'):
        fb='#include <linux/fb.h>'
        if text.count(fb)!=1:
            raise ValueError('fb include')
        text=text.replace(fb,'#if !defined(__sun)\n'+fb+'\n#elif defined(X11_FOUND)\n'
                          '#include <X11/Xlib.h>\n#endif')
        if name!='media_libva.cpp':
            end='    mediaDrvCtx->uiDisplayHeight = vsinfo.yres;'
            a=text.index('    int32_t fd ',text.index('GetDisplayInfo(VADriverContextP ctx)'))
            b=text.index(end,a)+len(end)
            if 'FBIOGET_VSCREENINFO' not in text[a:b]:
                raise ValueError('display metadata')
            text=text[:a]+INFO+text[a:b]+'\n#endif'+text[b:]
    if name in ('media_libva.cpp','media_libva_interface_next.h','media_libva_interface_next.cpp'):
        lib='#define X11_LIB_NAME "libX11.so.6"'
        if text.count(lib)!=1:
            raise ValueError('libX11')
        text=text.replace(lib,'#if defined(__sun)\n#define X11_LIB_NAME "libX11.so.4"\n#else\n'+lib+'\n#endif')
    return text


def apply(root,log,edit):
    for rel,sha in FILES.items():
        p=root/rel
        if hashlib.sha256(p.read_bytes()).hexdigest()!=sha:
            raise ValueError('media input '+rel)
        text=p.read_text()
        edit(p,[(text,adapt(p.name,text))],log)


def selection(db,additional=frozenset()):
    result={name:[] for name in TARGETS|SYSTEM|additional}
    for c in db:
        name=Path(c['file']).name
        if name in result:
            result[name].append(c['output'])
    if any(not result[key] for key in TARGETS|additional):
        raise ValueError('missing failure targets')
    return {k:result[k] for k in sorted(result) if result[k]}


def graph_targets(directory, selected, listing):
    """Match CMake outputs to exact Ninja names without basename guessing."""
    root=Path(directory)
    expected=set()
    for name,outputs in selected.items():
        for output in outputs:
            path=(root/output).relative_to(root)
            if '..' in path.parts or path.name!=name+'.o' or path in expected:
                raise ValueError('invalid object '+str(path))
            expected.add(path)
    matches={}
    for line in listing.splitlines():
        target,sep,rule=line.rpartition(': ')
        if not sep or not rule:
            continue
        p=root/target
        if not p.is_relative_to(root):
            continue
        rel=p.relative_to(root)
        if rel in expected:
            if rel in matches or rule=='phony' or target.startswith('-'):
                raise ValueError('invalid target '+target)
            matches[rel]=target
    if not expected or expected!=set(matches):
        raise ValueError('missing Ninja targets '+repr(sorted(expected-set(matches))))
    return sorted(matches.values())
