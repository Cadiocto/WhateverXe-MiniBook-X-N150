"""Portable, isolated GETPARAM and SET_PAT tests on f65a9df3. No ioctl entry."""
from pathlib import Path
import tempfile,hashlib,subprocess as sp,sys,json,re
HERE=Path(__file__).resolve().parent
PORT='f65a9df3079f57a8479cd1d966bcd400e5def710'
UAPI='6a6c165125a03132fc6f616cd0dc7938b7d8a81b01073e19f8b9fd4bcbc19e0e'


def get(path,expected):
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=expected:raise ValueError(path.name)
    return b.decode()


def selection(src):
    out=[src[:src.index('*/')+2],f'/* include/uapi/drm/i915_drm.h, illumos-drm {PORT} */']
    out.extend(re.findall(r'^#define[ \t]+(?:I915_PARAM_\w+|I915_SCHEDULER_CAP_SEMAPHORES)\s+[^\n]+',src,re.M))
    for name in ('i915_user_extension','drm_i915_gem_create_ext_set_pat','drm_i915_getparam'):
        i=src.index('struct '+name+' {')
        out.append(src[i:src.index('\n};',i)+3])
    out.append(re.search('^typedef struct drm_i915_getparam .*?;',src,re.M)[0])
    return '\n'.join(out)+'\n'


def check(port=None):
    service=get(HERE/'upstream/i915_getparam.c','e2f14d7c2eb837102d76758fce8a25b0deb02aba42af8c9a98a8c3b501759968')
    gem=get(HERE.parent/'run011/upstream/i915_gem_create.c','517983ad186a27c582e820481ff0e569b22da19a93a5761028ec8628b1261e8c')
    decl=get(HERE/'upstream/params.h','19abeee49e4562e322be92994874a19572c1e9c478a5d538efabf37924a22b1b')
    if port:
        root=port/'usr/src/contrib/linux'
        if decl!=selection(get(root/'include/uapi/drm/i915_drm.h',UAPI)):raise ValueError('uapi')
        if service!=(root/'drivers/gpu/drm/i915/i915_getparam.c').read_text():raise ValueError('port')
        if gem!=(root/'drivers/gpu/drm/i915/gem/i915_gem_create.c').read_text():raise ValueError('gem')
    tables=json.loads((HERE.parent/'evidence/run010/k02-tables.json').read_text())
    for name in ('headless','display'):
        for fn,cmd in [('I915_GETPARAM','c0106446'),('I915_GEM_CREATE_EXT','c018647c')]:
            row,=[r for r in tables[name]['rows'] if r['name']==fn]
            if row!=dict(name=fn,handler=fn.lower()+'_ioctl',cmd=cmd,flags=32):raise ValueError(fn)
    with tempfile.TemporaryDirectory() as work:
        d=Path(work)
        (d/'handlers.inc').write_text(service[service.index('int i915_getparam_ioctl'):]+
            gem[gem.index('static int ext_set_pat'):gem.index('static const i915_user_extension_fn create_extensions')])
        sp.run(['gcc','-std=c11','-Wall','-Werror','-O1','-g','-fno-omit-frame-pointer',
            '-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-I',d,
            HERE/'param12.c','-o',d/'test'],check=True)
        return sp.check_output([d/'test'],text=True,timeout=20)


if __name__=='__main__':print(check(*map(Path,sys.argv[1:])),end='')
