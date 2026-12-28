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
};
struct intel_display { int active; };
struct pci_device_id { uintptr_t driver_data; };
struct pci_dev { unsigned devfn, device, flags, len; void *data; };
struct drm_i915_private {
    int drm;
    struct { int phase, closed; struct { int lock; } check3; } i915n;
    struct intel_display *display;
    int params, generation;
};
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
#define mutex_init(p) (*(p)=1)
#define i915_params_copy(p,v) (*(p)=1)
#define i915_params_free(p) do { assert(*(p)==1); ++frees; *(p)=0; } while (0)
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
static int i915n_private_prepare(struct drm_i915_private *d) { (void)d; abort(); }
#define i915_live_selftests(p) (abort(),0)
#define i915_perf_selftests(p) (abort(),0)
#define i915_pci_remove(p) abort()
#define i915n_owner_status(d,n) (abort(),0)
#include "probe.inc"
int main(void)
{
    const int expected[] = { ENODEV, ENODEV, ENODEV, ENODEV, ENXIO,
        ENXIO, EPROBE_DEFER, EPERM, EIO, EBUSY, EIO, ENOMEM, EIO };
    for (scenario=0; scenario<13; ++scenario) {
        struct intel_device_info info={
            .__runtime.graphics.ip.ver=12,.require_force_probe=scenario==1
        };
        struct pci_device_id match = { (uintptr_t)&info };
        struct pci_dev p = { .devfn=0x10+(scenario==3), .device=0x46d4,
            .flags=scenario==4?IORESOURCE_UNSET:1, .len=scenario==5?0:0x1000000,
            .data=scenario==9?&screen:NULL };
        enables=disables=creates=displays=drops=frees=0;
        dev=(struct drm_i915_private){0};
        assert(i915_pci_probe(&p,&match)==-expected[scenario]);
        assert(p.data==(scenario==9?&screen:NULL));
        assert(enables==(!scenario||scenario>=10));
        assert(creates==(!scenario||scenario>=11) && disables==creates);
        assert(displays==(!scenario||scenario==12) && frees==displays);
        assert(drops==!scenario && !dev.display && !dev.params);
        if (!scenario) assert(dev.generation==12 && dev.i915n.check3.lock);
    }
    puts("PCI -> probe -> create -> Gen12 ENODEV, display removed once, PCI disabled once, params and drvdata cleared. 12 earlier failures. RAM only.");
    return 0;
}
