/* SPDX-License-Identifier: MIT
 * Reduced PCI wrapper only. The real PCI table, types, IP and revision
 * helpers are compiled separately by tl13/gen12/runtime.sh. */
#define BIT(n) (1U<<(n))
enum { RCS0=0, STEP_NONE=0, STEP_A0=1, INTEL_PPGTT_FULL=2,
    I915_GTT_PAGE_SIZE_4K=4096 };
static const struct intel_device_info caps={
    .platform_engine_mask=BIT(RCS0),.dma_mask_size=39
};
struct intel_runtime_info {
    struct { struct { unsigned ver, rel; } ip; } graphics, media;
    unsigned ppgtt_type, ppgtt_size, page_sizes, gfx, video;
};
static struct intel_runtime_info runtime;
#define INTEL_INFO(d) (&caps)
#define RUNTIME_INFO(d) (&runtime)
#define INTEL_DEVID(d) to_pci_dev((d)->drm.dev)->device
#define INTEL_REVID(d) to_pci_dev((d)->drm.dev)->revision
#define HAS_GMD_ID(d) false
#define INTEL_GRAPHICS_STEP(d) runtime.gfx
#define INTEL_MEDIA_STEP(d) runtime.video
static void intel_device_info_runtime_init_early(struct drm_i915_private *d)
{
    assert(d==&dev && d->i915n.check3.prepared && d->i915n.check3.private_epoch==77);
    runtime.graphics.ip.ver=runtime.media.ip.ver=d->generation;
}
static void intel_step_init(struct drm_i915_private *d)
{
    assert(d==&dev && runtime.graphics.ip.ver==12 && !runtime.gfx && !runtime.video);
    runtime.gfx=runtime.video=STEP_A0;
}
#include <i915n_adln_runtime.h>
