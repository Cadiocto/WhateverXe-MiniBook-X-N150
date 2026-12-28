/* SPDX-License-Identifier: MIT
 * Run the real stolen-region selection and its private operations.
 * Fake region creation records arguments. No PCI or memory access.
 */
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
typedef uint16_t u16;
typedef uint64_t resource_size_t;
struct drm_i915_gem_object;
struct drm_i915_private {
    struct { struct { uint64_t private_epoch; } check3; } i915n;
    struct { int stolen_lock; } mm;
};
struct intel_memory_region;
struct intel_memory_region_ops {
    int (*init)(struct intel_memory_region *);
    int (*release)(struct intel_memory_region *);
    int (*init_object)(struct intel_memory_region *,struct drm_i915_gem_object *,
        resource_size_t,resource_size_t,resource_size_t,unsigned);
};
struct intel_memory_region {
    struct drm_i915_private *i915;
    const struct intel_memory_region_ops *ops;
    bool private;
    uint64_t start, size;
};
static struct intel_memory_region region;
static const struct intel_memory_region_ops i915_region_stolen_smem_ops;
static struct { uint64_t start, end; } intel_graphics_stolen_res;
#define resource_size(r) ((r)->end - (r)->start + 1)
#define PAGE_SIZE 4096
#define IS_ERR(ptr) (!(ptr))
#define mutex_init(p) do { assert(!*(p)); *(p)=1; } while (0)
#define mutex_destroy(p) do { assert(*(p)==1); *(p)=0; } while (0)
static int fail;
static struct intel_memory_region *intel_memory_region_create(
    struct drm_i915_private *dev, uint64_t start, uint64_t size,
    uint64_t page, uint64_t io, uint64_t length, u16 t, u16 i,
    const struct intel_memory_region_ops *ops)
{
    assert(page==4096 && !io && !length && t==3 && !i);
    if (fail) return NULL;
    region=(struct intel_memory_region){dev,ops,false,start,size};
    if (ops->init) assert(!ops->init(&region));
    return &region;
}
static void intel_memory_region_set_name(struct intel_memory_region *r,const char *name)
{ assert(r==&region && name); }
#include "reserve.inc"
int main(void)
{
    struct drm_i915_private dev={0};
    for (unsigned n=0;n<3;n++) {
        uint64_t epoch=n==2 ? UINT64_MAX : n;
        dev.i915n.check3.private_epoch=epoch;
        intel_graphics_stolen_res.start=0x1a0000000ULL;
        intel_graphics_stolen_res.end=0x1a1ffffffULL;
        fail=1;
        assert(!i915_gem_stolen_smem_setup(&dev,3,0) && !dev.mm.stolen_lock);
        fail=0;
        struct intel_memory_region *m=i915_gem_stolen_smem_setup(&dev,3,0);
        assert(m && m->private && m->i915==&dev);
        if (!AFTER || !epoch) {
            assert(m->start==0x1a0000000ULL && m->size==(32ULL<<20));
            assert(m->ops==&i915_region_stolen_smem_ops);
        } else {
            assert(!m->start && !m->size && dev.mm.stolen_lock);
            dev.i915n.check3.private_epoch=0;
            assert(m->ops->init_object(m,NULL,0,4096,4096,0)==-ENODEV);
            assert(!m->ops->release(m) && !dev.mm.stolen_lock);
        }
    }
}
