"""Private i915 build header. Use the actual Intel declarations from the input."""
import hashlib
from pathlib import Path
import re
from media_abi import stripped

MEDIA='80084173cf4c080b9e8468777498d09e97591d53c90600df030ba564b861b1a5'
GFX='7e75c6d3695188d95840e744f77e076158c8491630965181ef6dbb1309056c9a'
TARGET='6a6c165125a03132fc6f616cd0dc7938b7d8a81b01073e19f8b9fd4bcbc19e0e'
REL='media_softlet/linux/common/os/i915/include/uapi/i915_drm.h'
BASE='i915_user_extension'
EXT='drm_i915_gem_create_ext_set_pat'
KEY='I915_GEM_CREATE_EXT_SET_PAT'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def declaration(text,name):
    matches=re.findall(r'^struct '+name+r' \{.*?^\};',text,re.M|re.S)
    if len(matches)!=1:
        raise ValueError(name)
    return matches[0]


def fields(text,name):
    return ' '.join(stripped(declaration(text,name)).split())


def compose(sdk,original):
    if sha(sdk)!=GFX or sha(original)!=MEDIA:
        raise ValueError('unreviewed i915 headers')
    oi,up=sdk.decode(),original.decode()
    if fields(oi,BASE)!=fields(up,BASE) or KEY in oi or EXT in oi:
        raise ValueError('incompatible base')
    # One extra pair of parentheses around the number. Preserve direction,
    # command, argument type, include guard and all remaining OI definitions.
    before='DRM_IOW( DRM_COMMAND_BASE + DRM_I915_GETPARAM, drm_i915_getparam_t)'
    after='DRM_IOW((DRM_COMMAND_BASE + DRM_I915_GETPARAM), drm_i915_getparam_t)'
    if oi.count(before)!=1:
        raise ValueError('GETPARAM')
    oi=oi.replace(before,after)
    name,=re.findall(r'^#define '+KEY+r' 2$',up,re.M)
    intro=up[:up.index('*/')+2]
    base=declaration(oi,BASE)
    extension='\n'.join(['#if defined(__sun)',intro,name,declaration(up,EXT),'#endif'])
    return oi.replace(base,base+'\n'+extension).encode()


def audit(media,port,target):
    upstream=(media/REL).read_bytes()
    sdk=(port/'usr/src/uts/common/drm/i915_drm.h').read_bytes()
    header=(target/'usr/src/contrib/linux/include/uapi/drm/i915_drm.h').read_bytes()
    driver=(target/'usr/src/contrib/linux/drivers/gpu/drm/i915/gem/i915_gem_create.c').read_bytes()
    merged=compose(sdk,upstream)
    if sha(header)!=TARGET or b'[I915_GEM_CREATE_EXT_SET_PAT] = ext_set_pat,' not in driver:
        raise ValueError('target')
    rows={}
    for struct in (BASE,EXT,'drm_i915_gem_create_ext'):
        def layout(data):
            return ' '.join(stripped(re.sub(r'^#define .*$', '',declaration(data.decode(),struct),
                                              flags=re.M)).split())
        rows[struct]=layout(merged)
        if any(layout(other)!=rows[struct] for other in (header,upstream)):
            raise ValueError(struct)
    if '#define '+KEY+' 2' not in header.decode().splitlines():
        raise ValueError('target name')
    return dict(media=MEDIA,port=GFX,target=TARGET,create_source=sha(driver),private=sha(merged),
                declarations=rows,extension=2,execution='NOT TESTED')


if __name__=='__main__':
    import sys,json
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2))
