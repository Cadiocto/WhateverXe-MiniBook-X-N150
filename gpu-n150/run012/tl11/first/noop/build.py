# SPDX-License-Identifier: MIT
from pathlib import Path
import json,shlex,subprocess,sys
out=Path(__file__).resolve().parent
tree=Path(sys.argv[1]).resolve()
b=tree/'build'
src=tree/'mesa/src'
def run(*a):
    subprocess.run(a,cwd=b,check=True)
args=shlex.split(next(c['command'] for c in json.loads((b/'compile_commands.json').read_text())
                      if c['file'].endswith('/dev/intel_device_info.c')))
args=args[:args.index('-MD')]+['-I'+str(src/'drm-shim'),'-fdiagnostics-color=never']
def edit(p,old,new):
    s=p.read_text()
    assert s.count(old)==1,old
    dst=out/p.name
    dst.write_text(s.replace(old,new))
    return dst
dev=edit(src/'drm-shim/device.c','create->handle = 1; /* 0 is invalid */',
        'static unsigned serial;\n   create->handle = __atomic_add_fetch(&serial, 1, __ATOMIC_RELAXED);')
dev.write_text(dev.read_text().replace('ioctl_fn_t core_ioctls[] = {',
              '#include "wait.c"\nioctl_fn_t core_ioctls[] = {')
              .replace('[_IOC_NR(DRM_IOCTL_SYNCOBJ_WAIT)] = drm_shim_ioctl_stub,',
                       '[_IOC_NR(DRM_IOCTL_SYNCOBJ_WAIT)] = n150_shim_wait,'))
shim=edit(src/'intel/tools/intel_noop_drm_shim.c','[DRM_I915_GEM_EXECBUFFER2] = i915_ioctl_noop,',
        '[DRM_I915_GEM_EXECBUFFER2] = n150_shim_exec,')
shim.write_text(shim.read_text().replace('static ioctl_fn_t driver_ioctls[] = {',
                  '#include "snapshot.c"\nstatic ioctl_fn_t driver_ioctls[] = {'))
gen=out/'intel_device_info_serialize.c'
run(sys.executable,'-B',src/'intel/dev/intel_device_info_serialize_gen_c.py',gen)
objects=[]
for path in [src/'drm-shim/drm_shim.c',dev,shim,src/'util/parson.c',gen]:
    obj=out/(path.name+'.o')
    objects.append(obj)
    run(*args,'-c',path,'-o',obj)
objs=sorted((b/'src/intel/dev/libintel_dev.a.p').glob('*.o'))+sorted((b/'src/intel/common/libintel_common.a.p').glob('*.o'))
assert objs
run('ar','rcs',out/'dev.a',*objs)
libs=sorted((b/'src/util').glob('libmesa_util*.a')) + [b/'src/util/blake3/libblake3.a',b/'src/c11/impl/libmesa_util_c11.a']
run('c++','-shared','-fPIC','-Wl,-z,defs,--gc-sections','-o',out/'libn150_noop.so',*objects,
    '-Wl,--start-group',out/'dev.a',*libs,'-Wl,--end-group',
    '-l:libdrm.so.2','-lexpat','-lzstd','-lz','-pthread','-lm','-ldl')
