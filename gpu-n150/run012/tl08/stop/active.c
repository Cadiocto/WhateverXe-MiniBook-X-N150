/* Compile the complete i915 source. Only the closed ACTIVE/LIVE branch
 * is exercised. An unexpected dependency on hardware must fail the link. */
#include "../../tl07/pci/submission.c"

static struct drm_i915_private live;
static struct i915_vma scratch;
static struct i915_request pending;

bool check_retention(struct pci_dev *d, bool registered, int primary)
{
    struct i915n_lifetime *life = &live.i915n;
    int phase = registered ? I915N_LIVE : I915N_ACTIVE;
    int result;

    live.drm.dev = &d->dev;
    live.do_release = true;
    *life = (struct i915n_lifetime){
        .phase = phase, .irq_ready = true, .mmio_ready = true,
        .display_ready = true, .gem_registered = registered,
        .gt[0] = I915N_GT_READY, .scratch[0] = &scratch,
        .requests[0][0] = &pending
    };
    result = i915n_retain(&live, primary, 0);
    return result == (primary < 0 ? primary : -EOPNOTSUPP) &&
        life->primary_error == primary && life->stop_error == -EOPNOTSUPP &&
        life->phase == phase && life->closed && !live.do_release &&
        atomic_read(&life->tlb_failed) && life->irq_ready && life->mmio_ready &&
        life->display_ready && life->gem_registered == registered &&
        life->gt[0] == I915N_GT_READY && life->scratch[0] == &scratch &&
        life->requests[0][0] == &pending && i915n_release_blocked(&live) &&
        !i915n_submission_enter(&live);
}

/* Both states must return before even requesting IRQ teardown. */
bool i915n_irq_close(struct drm_i915_private *i915)
{
    __builtin_trap();
}
