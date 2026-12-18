"""Measure the build's own source paths and generated server headers."""
import hashlib
import re
from contract import require,ABI
ANCHORS={
 'hw/xfree86/dixmods/glxmodule.c':['glxModuleData','ABI_EXTENSION_VERSION',
                 'LoaderSymbol("__glXDRI2Provider")','GlxPushProvider(provider)','xorgGlxCreateVendor()'],
 'hw/xfree86/dixmods/Makefile.am':['libglx.la','libglxdri.la','if DRI2'],
 'hw/xfree86/Makefile.am':['libglxvnd.la','libdri3.la'],
 'hw/xfree86/common/xf86Config.c':['.name = "glx"'],
 'hw/xfree86/drivers/modesetting/driver.c':['ABI_VIDEODRV_VERSION','modesettingModuleData'],
 'glamor/glamor_eglmodule.c':['ABI_ANSIC_VERSION','glamoreglModuleData'],
 'glamor/glamor_egl.c':['gbm_create_device','eglInitialize','dri3_screen_init'],
 'glx/glxdri2.c':['__glXDRI2Provider'],
 'glx/glxdricommon.c':['LIBGL_DRIVERS_PATH','DRI_DRIVER_PATH'],
 'mi/miinitext.c':['GlxExtensionInit','present_extension_init','dri3_extension_init']}
MESA={'src/glx/glxext.c':['GLX_DRIVER_DRI3','dri3_create_screen'],
      'src/glx/dri3_glx.c':['dri3_create_screen'],
      'src/gallium/targets/dril/meson.build':['with_gallium_iris']}


def references(src,anchors):
    out={}
    for rel,names in anchors.items():
        raw=(src/rel).read_bytes()
        lines=raw.decode().splitlines()
        found={name:[n for n,l in enumerate(lines,1) if name in l] for name in names}
        require(all(found.values()),rel)
        out[rel]=dict(sha256=hashlib.sha256(raw).hexdigest(),lines=found)
    return out


def abi(path):
    s=path.read_text()
    result={name:[int(a),int(b)] for name,a,b in re.findall(
        r'#define\s+ABI_(\w+)_VERSION\s+SET_ABI_VERSION\((\d+),\s*(\d+)\)',s)}
    require(all(result.get(k)==v for k,v in ABI.items()),'module ABI')
    return result
