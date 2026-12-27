# SPDX-License-Identifier: MIT
"""Compile the edited upstream entry points against TL09's pinned DRM UAPI."""
from pathlib import Path
import io
import re
import subprocess as sp
import sys

base, repo, out = (Path(a) for a in sys.argv[1:4])
assert __debug__ and sys.argv[4] in ('before', 'after')
fixed = sys.argv[4] == 'after'
sys.path.insert(0, str(repo / 'gpu-n150/run008'))
import fences06, va06, port

out.mkdir()
source = base / 'inputs/render/upstream'
headers = base / 'work/A1/usr/src/contrib/linux/include/uapi/drm'


def part(s, a, b):
    start = s.index(a)
    return s[start:s.index(b, start + len(a))]


def compile_run(name, code):
    path = out / name
    path.write_text(code)
    sp.run(['gcc' if name.endswith('.c') else 'g++', '-O1', '-no-pie',
            '-fno-sanitize-recover=all', '-fsanitize=address,undefined',
            '-DFIXED=' + str(int(fixed)), path, '-o', out / 'test'], check=True)
    sp.run([out / 'test'], check=True, timeout=15)


for rel, transform in ((fences06.IRIS, fences06.iris), (fences06.MEDIA, fences06.media)):
    path = out / rel
    path.parent.mkdir(parents=True)
    path.write_bytes((source / path.name).read_bytes())
    print(path.name, transform(out, io.StringIO(), port.edit), flush=True)
print('PRIME', va06.apply(out, io.StringIO(), port.edit), flush=True)

sync = (headers / 'drm.h').read_text()
(out / 'sync_uapi.h').write_text(part(sync, 'struct drm_syncobj_create {',
    'struct drm_syncobj_transfer {') + '\n#define DRM_IOWR(n,t) _IOWR(0x64,n,t)\n' +
    '\n'.join(x for x in sync.splitlines() if
              re.match(r'^#define DRM_IOCTL_SYNCOBJ_(?:CREATE|DESTROY|HANDLE_TO_FD|FD_TO_HANDLE)\s', x)) + '\n')
x = (out / fences06.IRIS).read_text()
(out / 'iris_body.h').write_text(
    part(x, 'static uint32_t\ngem_syncobj_create', 'void\niris_syncobj_signal') +
    part(x, 'static int\nsync_merge_fd', 'static void\niris_fence_signal'))
fixture = (base / 'inputs/render/tests/iris.c').read_text()
fixture = fixture[:fixture.index('int main(void)')]
fixture = fixture.replace('if (!a->flags) { a->handle = 33; ++t.handles; }',
                          'if (!a->flags) { a->handle = 0; }')
fixture = fixture.replace('else assert(a->flags == 1 && a->handle == 33);',
                          'else {assert(a->flags == 1 && a->handle == 33); a->handle = 54;}')
compile_run('iris.c', fixture + r'''
int main(void) {
    struct iris_screen screen = {50};
    struct pipe_context pc = {(struct pipe_screen *)&screen};
    struct pipe_fence_handle *out = NULL;
    iris_fence_create_fd(&pc, &out, 99, PIPE_FD_TYPE_SYNCOBJ);
    assert(t.imports == 1 && !t.destroys);
    if (FIXED) {
        assert(!out && !t.allocs);
    } else {
        assert(out && !out->fine[0]->syncobj->handle);
        free(out->fine[0]->syncobj);
        free(out->fine[0]);
        free(out);
    }
    clean();
    out = NULL;
    iris_fence_create_fd(&pc, &out, 99, PIPE_FD_TYPE_NATIVE_SYNC);
    if (FIXED) {
        assert(!out && t.destroys == 1 && !t.allocs);
    } else {
        assert(out && out->fine[0]->syncobj->handle == 54 && t.handles == 1);
        free(out->fine[0]->syncobj);
        free(out->fine[0]);
        free(out);
        gem_syncobj_destroy(screen.fd, 33);
    }
    clean();
    puts(FIXED ? "Iris zero and changed id rejected, owned id released PASS" :
                 "Iris published zero and changed ids, lost original id reproduced");
}
''')
uapi = (headers / 'i915_drm.h').read_text()
(out / 'uapi.h').write_text(''.join(part(uapi, 'struct '+n+' {', '\n};') + '\n};\n'
    for n in ('drm_i915_query_item', 'i915_engine_class_instance', 'drm_i915_engine_info',
              'drm_i915_query_engine_info', 'drm_i915_gem_busy', 'drm_i915_gem_get_tiling')))
x = (out / fences06.MEDIA).read_text()
(out / 'source.h').write_text(part(x, 'static struct mos_linux_bo *\nmos_gem_bo_create_from_prime(',
                                     'static int\nmos_gem_bo_export_to_prime('))
fixture = (base / 'inputs/va/cases.cpp').read_text().split('int main()')[0]
fixture = fixture.replace('ioctls++; *p=17;', 'ioctls++; *p=mode==20 ? 0 : 17;')
compile_run('media.cpp', fixture + r'''
int main() {
    mos_bufmgr_gem m = {};
    auto b = &m.bufmgr;
    m.named.next = &m.named;
    mos_drm_bo_alloc_prime info = {7,4096,"film"};
    if (FIXED) {
        info.prime_fd=-1;
        assert(!mos_gem_bo_create_from_prime(b,&info));
        assert(!mos_gem_bo_create_from_prime(b,nullptr));
        assert(!mos_gem_bo_create_from_prime(nullptr,&info));
        assert(!ioctls && !heap && !m.lock);
        info.prime_fd=7;
    }
    for (mode=20; mode<=21; ++mode) {
        info.size = mode==20 ? 4096 : 8192;
        auto p = mos_gem_bo_create_from_prime(b,&info);
        assert(!m.lock);
        if (FIXED) {
            assert(!p && !heap && closed==(mode==21) && m.named.next==&m.named);
        } else {
            assert(p && (mode==20 ? !p->handle : p->size<info.size));
            free(p);
            m.named.next = &m.named;
        }
    }
    mode=0;
    info.size=4096;
    auto p = mos_gem_bo_create_from_prime(b,&info);
    assert(p && heap==1 && !m.lock);
    info.size=8192;
    const int old_closed=closed;
    auto alias = mos_gem_bo_create_from_prime(b,&info);
    assert(!m.lock && closed==old_closed && heap==1);
    assert(FIXED ? !alias : alias==p);
    assert(((mos_bo_gem*)p)->refcount==(FIXED ? 1 : 2));
    info.size=2048;
    assert(mos_gem_bo_create_from_prime(b,&info)==p && heap==1 && !m.lock);
    free(p);
    assert(!heap);
    puts(FIXED ? "iHD zero handle, short dma-buf, alias rejection and valid reuse PASS" :
                 "iHD published zero handle and undersized fresh/aliased dma-buf reproduced");
}
''')
