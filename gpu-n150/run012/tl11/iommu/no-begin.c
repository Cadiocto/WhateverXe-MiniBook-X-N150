// SPDX-License-Identifier: MIT
/* Invoke the real cancel and close functions before a grant exists.
 * The mock i915 lifetime carries the joined test's actual DRM pointer. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include "check3_session.h"
#define READ_ONCE(p) (p)
#define WRITE_ONCE(p,v) ((p) = (v))
#define atomic_fetch_or(mask,ptr) ((void)(*(ptr) |= (mask)))
#define atomic_read_acquire(p) (*(p))
#define I915N_SUBMIT_STOP 0x40000000
struct drm_device;
struct drm_file;
struct i915n_check3 {
	int lock;
	bool stopping, cpu_revoked;
	void *owner, *ctx, *obj, *rq, *timeline;
	struct drm_file *file;
	struct drm_file *bound_file;
	struct n150_check3_session session;
};
struct i915n_lifetime {
	int submission_gate;
	bool closed;
	struct i915n_check3 check3;
};
struct drm_i915_private {
	struct drm_device *drm;
	struct i915n_lifetime i915n;
	bool do_release;
};
extern int lkpi_npe_cutoff(struct drm_device *, uint64_t);
static int cutoffs;
static int cutoff(struct drm_device **drm, uint64_t gen)
{
	assert(!gen && *drm && !cutoffs);
	int ret = lkpi_npe_cutoff(*drm, gen);
	assert(!ret);
	++cutoffs;
	return ret;
}
#define lkpi_npe_cutoff(d,g) cutoff(d,g)
static bool mutex_trylock(int *lock)
{
	if (*lock) return false;
	*lock = 1;
	return true;
}
static void mutex_lock(int *lock) { assert(mutex_trylock(lock)); }
static void mutex_unlock(int *lock) { assert(*lock == 1); *lock = 0; }
static int check3_collect(struct i915n_check3 *c)
{
	assert(!c->ctx && !c->session.live && c->lock);
	return 0;
}
static bool i915n_release_blocked(struct drm_i915_private *i)
{ (void)i; return false; }
static int unexpected_stop(void *arg, struct n150_c3_stop *s)
{ (void)arg; (void)s; abort(); }
static const struct n150_check3_ops check3_ops = { .stop = unexpected_stop };
#include "cancel.h"

int cancel_without_begin(struct drm_device *drm)
{
	struct drm_i915_private dev = { .drm = drm, .do_release = true };
	struct i915n_check3 *c = &dev.i915n.check3;
	c->owner = c;
	cutoffs = 0;
	int ret = i915n_check3_cancel(&dev);
	assert(cutoffs == 1 && dev.i915n.closed && !dev.do_release);
	assert(dev.i915n.submission_gate == I915N_SUBMIT_STOP && !c->lock);
	assert(c->session.spent && !c->session.live && !c->cpu_revoked);
	assert(!c->session.last.grant.generation && !c->session.last.stop.flags);
	return ret;
}
