/* SPDX-License-Identifier: MIT
 * Host-only PCI and DDI fixtures. The 46D4 match, Gen12 and platform are
 * checked separately by owner/admission.py. No successful GPU role here.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#define __illumos__ 1
#define IMMU_NPE_RETIRE 1
#define EPROBE_DEFER 517
#define I915N_NEW 0
#define IORESOURCE_UNSET 2
struct intel_device_info {
    struct { struct {struct {int ver;} ip;} graphics;} __runtime;
    bool require_force_probe;
    unsigned platform_engine_mask, dma_mask_size;
};
struct intel_display { int active; };
struct pci_device_id { uintptr_t driver_data; };
#include <string.h>
typedef uint32_t u32;
typedef uint64_t u64;
#include <i915n_check3.h>
struct lkpi_npe_stage {
    const struct i915n_check3_owner *check3, *check3_seen;
    const void *console, *check3_console;
    u64 check3_epoch;
    bool visited, removing, reported, check3_validated, check3_claimed;
};
struct pci_bus { int domain_nr, number; };
struct pci_dev {
    unsigned devfn, device, flags, len;
    void *data;
    int vendor, subsystem_device, subsystem_vendor, revision, class, dev;
    struct pci_bus *bus;
    struct lkpi_npe_stage *lp_stage;
};
struct drm_device { int *dev; bool registered; void *primary, *render; };
struct drm_i915_private {
    struct drm_device drm;
    struct {
        int phase, closed, private_objects, defer_lock, deferred_bo, deferred_vm;
        struct i915n_check3 check3;
    } i915n;
    struct intel_display *display;
    struct { int enable_guc; } params;
    int generation;
};
#define PCI_BASE_CLASS_DISPLAY 3
#define pci_domain_nr(b) ((b)->domain_nr)
#define pci_dev_id(p) (((p)->bus->number<<8)|(p)->devfn)
#define IS_ALDERLAKE_P(i) (scenario!=23)
#define IS_ALDERLAKE_P_N(i) (scenario!=22)
#define noinline __attribute__((__noinline__))
#define lkpi_pdev(p) (p)
#define to_pci_dev(p) ((struct pci_dev *)((char *)(p)-offsetof(struct pci_dev,dev)))
#define atomic_set(p,v) (*(p)=(v))
#define spin_lock_init(p) (*(p)=1)
#define init_llist_head(p) (*(p)=1)
#include <stddef.h>
static struct drm_i915_private dev;
static struct intel_display screen;
static int scenario, enables, disables, creates, displays, drops, frees;
#define PCI_FUNC(n) ((n)&7)
#define id_blocked(n) (scenario==2)
#define id_forced(n) false
#define dev_info(...) ((void)0)
#define add_taint(...) abort()
#define intel_mmio_bar(gen) ((gen)>=3?0:1)
#define pci_resource_flags(p,b) ((b)==0?(p)->flags:0)
#define pci_resource_len(p,b) ((b)==0?(p)->len:0)
#define intel_display_driver_probe_defer(p) (scenario==6)
#define lkpi_pci_probe_permitted(p) (scenario==7 ? -EPERM : scenario==8 ? 1 : 0)
#define pci_get_drvdata(p) ((p)->data)
#define pci_set_drvdata(p,v) ((p)->data=(v))
#define pdev_to_i915(p) ((struct drm_i915_private *)(p)->data)
#define pci_enable_device(p) (++enables,scenario==10?-EIO:0)
#define pci_disable_device(p) (++disables)
#define READ_ONCE(v) (v)
#define pr_err(...) ((void)0)
#define IS_ERR(v) ((intptr_t)(v)<0)
#define PTR_ERR(v) ((int)(intptr_t)(v))
#define ERR_CAST(v) ((void *)(v))
#define devm_drm_dev_alloc(...) (++creates,scenario==11?(void *)(intptr_t)-ENOMEM:&dev)
#define mutex_init(p) ((p)->held=1)
#define i915_params_copy(p,v) ((p)->enable_guc=scenario==24?3:-1)
#define i915_params_free(p) do { assert((p)->enable_guc==(scenario==24?3:-1)); ++frees; (p)->enable_guc=0; } while (0)
#define intel_device_info_driver_create(i,id,d) do { \
    assert((id)==0x46d4); (i)->generation=(d)->__runtime.graphics.ip.ver; \
} while (0)
#define intel_display_device_probe(...) (++displays, scenario==12?(void *)(intptr_t)-EIO:&screen)
#define intel_display_device_remove(x) do { assert((x)==&screen); ++drops; } while (0)
#define GRAPHICS_VER(i) ((i)->generation)
#define IS_VALLEYVIEW(i) false
#define IS_CHERRYVIEW(i) false
#define IS_GEN9_LP(i) false
#define IS_DGFX(i) false
#define drm_info(...) ((void)0)
static unsigned calls;
static int lkpi_npe_probe_epoch(struct drm_device *d, bool claimed, u64 *epoch)
{
    assert(d == &dev.drm && !claimed && d->registered && !d->render && !d->primary);
    ++calls;
    *epoch = (scenario==26 && calls==3) ? 78 : scenario==27 ? 0 : 77;
    return scenario==25 ? -EIO : 0;
}
#include "offer.inc"
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-parameter"
static int begin(struct drm_file *f, struct i915_gem_context *ctx, const u32 *id,
                 struct n150_c3_grant *g) { abort(); }
static bool valid(struct drm_file *f, const struct n150_c3_grant *g) { abort(); }
static int arm(struct drm_i915_gem_object *o, struct n150_c3_binding *b) { abort(); }
static int verify(struct i915_request *r, struct i915_vma *v, u32 x, u64 n,
                  struct i915_vma *w, const struct i915n_check3_span *s, u32 y,
                  struct i915n_check3_proof *p) { abort(); }
static int observe(struct i915_request *r, struct drm_i915_gem_object *o,
                   struct n150_c3_engine *e) { abort(); }
#pragma GCC diagnostic pop
#define i915_live_selftests(p) (abort(),0)
#define i915_perf_selftests(p) (abort(),0)
#define i915_pci_remove(p) abort()
#define i915n_owner_status(d,n) (abort(),0)
#include "probe.inc"
int main(void)
{
    const int expected[] = { ENODEV, ENODEV, ENODEV, ENODEV, ENXIO,
        ENXIO, EPROBE_DEFER, EPERM, EIO, EBUSY, EIO, ENOMEM, EIO };
    for (scenario=0; scenario<=32; ++scenario) {
        struct intel_device_info info={
            .__runtime.graphics.ip.ver=12,.require_force_probe=scenario==1
        };
        struct pci_device_id match = { (uintptr_t)&info };
        struct pci_dev p = { .devfn=0x10+(scenario==3), .device=0x46d4,
            .flags=scenario==4?IORESOURCE_UNSET:1, .len=scenario==5?0:0x1000000,
            .data=scenario==9?&screen:NULL };
        enables=disables=creates=displays=drops=frees=0;
        dev=(struct drm_i915_private){0};
        struct pci_bus bus = { .domain_nr=scenario==17, .number=scenario==18 };
        struct i915n_check3_owner ops = { begin,valid,arm,verify,observe };
        struct lkpi_npe_stage stage = { .check3=&ops, .console=&dev,
            .check3_console=&dev, .check3_epoch=77 };
        p.bus = &bus;
        p.class = 3 << 16;
        p.vendor = 0x8086;
        p.subsystem_vendor = 0x1e50;
        p.subsystem_device = 0x8039;
        p.lp_stage = &stage;
        dev.drm.dev = &p.dev;
        calls = 0;
#ifdef ADLN_RUNTIME
        runtime=(struct intel_runtime_info){.ppgtt_type=INTEL_PPGTT_FULL,
            .ppgtt_size=48,.page_sizes=I915_GTT_PAGE_SIZE_4K};
#endif
        if (scenario >= 13) {
            dev.drm.registered = true;
            switch (scenario) {
            case 14: p.vendor++; break;
            case 15: p.subsystem_vendor++; break;
            case 16: p.subsystem_device++; break;
            case 19: p.revision++; break;
            case 20: p.class = 0; break;
            case 21: dev.drm.dev = NULL; break;
            case 28: stage.check3 = NULL; break;
            case 29: ops.arm = NULL; break;
            case 30: dev.drm.primary = &p; break;
            case 31: dev.drm.render = &p; break;
            case 32: stage.check3_console = &p; break;
            }
        }
        int want = scenario < 13 ? expected[scenario] : ENODEV;
#ifdef ADLN_PREFLIGHT
        if (scenario==23 || scenario==24 || scenario==28 || scenario==32)
            want = EOPNOTSUPP;
        if (scenario==25 || scenario==26 || scenario==27) want = EIO;
        if (scenario==29) want = EINVAL;
#endif
        assert(i915_pci_probe(&p,&match)==-want);
#ifdef ADLN_PREFLIGHT
#ifdef ADLN_RUNTIME
        assert(runtime.gfx==(scenario==13 ? STEP_A0 : STEP_NONE));
        assert(runtime.video==runtime.gfx);
        if (scenario==13) {
            assert(stage.check3_seen==&ops && calls==4);
        } else
#endif
        if (scenario==13 || scenario==26 || scenario==29) {
            assert(stage.check3_seen==&ops && calls==(scenario==29 ? 2 : 3));
        } else {
            assert(!stage.check3_seen);
            if (scenario<23 || scenario==30 || scenario==31) assert(!calls);
        }
#else
        assert(!calls && !stage.check3_seen);
#endif
        assert(!stage.check3_claimed && !stage.check3_validated);
        assert(!dev.i915n.check3.prepared && !dev.i915n.check3.private_epoch);
        assert(!dev.i915n.check3.installed.begin && !dev.i915n.check3.owner);
        assert(p.data==(scenario==9?&screen:NULL));
        assert(enables==(!scenario||scenario>=10));
        assert(creates==(!scenario||scenario>=11) && disables==creates);
        assert(displays==(!scenario||scenario>=12) && frees==displays);
        assert(drops==(!scenario||scenario>=13) && !dev.display && !dev.params.enable_guc);
        if (!scenario) assert(dev.generation==12 && dev.i915n.check3.lock.held);
    }
#ifdef ADLN_PREFLIGHT
    puts("Private 46D4 reached prepare exactly once, epoch rechecked, generic ENODEV upheld. 19 negative controls, no CLAIM.");
#else
    puts("Private 46D4 never reached prepare, zero epoch calls.");
#endif
    puts("PCI -> probe -> create -> Gen12 ENODEV, display removed once, PCI disabled once, params and drvdata cleared. 12 earlier failures. RAM only.");
    return 0;
}
