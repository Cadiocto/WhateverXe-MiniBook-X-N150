/* SPDX-License-Identifier: MIT
 * Host fixtures for the pinned i915 VMA functions. No device or DMA.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <assert.h>
#include <stdbool.h>
#include <string.h>
#include <errno.h>
#define BIT(n) (1U << (n))
#define BIT_ULL(n) (1ULL << (n))
#define unlikely(x) (x)
#define GEM_BUG_ON(x) assert(!(x))
#define atomic_read(p) __atomic_load_n(p,__ATOMIC_ACQUIRE)
#define atomic_dec(p) __atomic_fetch_sub(p,1,__ATOMIC_RELEASE)
#define drm_mm_node_allocated(n) (*(n))
#define i915_vma_is_closed(v) ((v)->closed)
#define i915_vma_is_ggtt(v) ((v)->ggtt)
#define assert_vma_held(v) assert((v)->locked)
#define i915n_memory_closed(d) ((d)->closed)
struct i915n_check3 { unsigned owner, private_epoch; };
struct drm_i915_private { struct { struct i915n_check3 check3; } i915n; bool closed; };
struct obj { struct { void *resv; } base; };
struct i915_vma {
    void *vm;
    struct obj *obj;
    bool closed, locked, node, ggtt, resource;
    unsigned flags;
};
struct eb_vma { struct i915_vma *vma; unsigned flags; };
struct args { unsigned buffer_count; };
struct ctx { void *vm; };
struct i915_execbuffer {
    struct drm_i915_private *i915;
    struct eb_vma *vma;
    struct args *args;
    unsigned buffer_count;
    struct ctx *gem_context;
};
static unsigned *fail_cas;
static bool atomic_try_cmpxchg(unsigned *p, unsigned *old, unsigned n)
{
    if (p==fail_cas) return false;
    return __atomic_compare_exchange_n(p,old,n,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
}
#include "logic.inc"
static void run(unsigned count)
{
    struct i915_vma v[I915N_CHECK3_MAX_OBJECTS];
    for (unsigned i=0;i<count;i++) {
        v[i]=(struct i915_vma){ .flags=I915_VMA_LOCAL_BIND };
        assert(try_qad_pin(&v[i],PIN_USER|PIN_VALIDATE));
        assert(!i915_vma_is_pinned(&v[i]));
    }
    printf("PIN_VALIDATE %u BO, placement OK and zero counted pins.\n",count);
#ifdef PRIVATE_PINS
    struct drm_i915_private d={ .i915n.check3={1,7} };
    struct obj objs[I915N_CHECK3_MAX_OBJECTS];
    struct eb_vma ev[I915N_CHECK3_MAX_OBJECTS];
    struct args args={count};
    struct ctx ctx={&d};
    struct i915_execbuffer eb={&d,ev,&args,count,&ctx};
    unsigned initial[I915N_CHECK3_MAX_OBJECTS];
    for (unsigned j=0;j<count;j++) {
        for (int k=0;k<15;k++) {
            struct i915n_exec_pins pins = { 0 };
            d.i915n.check3=(struct i915n_check3){1,7};
            d.closed=false;
            fail_cas=NULL;
            for (unsigned i=0;i<count;i++) {
                objs[i].base.resv=&objs[i];
                v[i]=(struct i915_vma){ .vm=&d, .obj=&objs[i],
                    .flags=I915_VMA_LOCAL_BIND+(i&1), .locked=true, .node=true, .resource=true };
                ev[i]=(struct eb_vma){ &v[i], __EXEC_OBJECT_HAS_PIN };
            }
            switch(k) {
            case 0: break;
            case 1: v[j].closed=true; break;
            case 2: v[j].flags|=I915_VMA_ERROR; break;
            case 3: v[j].flags=0; break;
            case 4: v[j].flags|=I915_VMA_OVERFLOW; break;
            case 5: v[j].flags|=I915_VMA_OVERFLOW-1; break;
            case 6: fail_cas=&v[j].flags; break;
            case 7: v[j].node=false; break;
            case 8: ev[j].flags=0; break;
            case 9: v[j].resource=false; break;
            case 10: v[j].vm=&ctx; break;
            case 11: v[j].obj->base.resv=NULL; break;
            case 12: v[j].ggtt=true; break;
            case 13: d.closed=true; break;
            case 14: d.i915n.check3.owner=0; break;
            }
            for (unsigned i=0;i<count;i++) initial[i]=v[i].flags;
            int rc=i915n_exec_hold(&eb,&pins);
            assert(!!rc==!!k && pins.count==(k==0 ? count : k>=13 ? 0 : j));
            for (unsigned i=0;i<count;i++)
                assert(v[i].flags==initial[i]+(i<pins.count));
            /* Ensure unwind follows the actual references, not a mutable array. */
            ev[0].vma=NULL;
            i915n_exec_drop(&pins);
            i915n_exec_drop(&pins);
            assert(!pins.count);
            for (unsigned i=0;i<count;i++) assert(v[i].flags==initial[i]);
        }
    }
    struct i915n_exec_pins pins = { 0 };
    d.i915n.check3=(struct i915n_check3){0};
    assert(!i915n_exec_hold(&eb,&pins) && !pins.count);
    printf("Private counted pins, %u acquisition/unwind cases and ordinary-role control.\n",count*15);
#endif
}
int main(int argc,char **argv)
{
    assert(argc==2);
#ifdef PRIVATE_PINS
    assert(!strcmp(argv[1],"after"));
#else
    assert(!strcmp(argv[1],"before"));
#endif
    run(2);
    run(9);
    run(I915N_CHECK3_MAX_OBJECTS);
    return 0;
}
