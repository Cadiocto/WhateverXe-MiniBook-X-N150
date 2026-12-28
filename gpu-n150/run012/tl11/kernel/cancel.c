// SPDX-License-Identifier: MIT
/* Invoke the real watchdog entry and postclose arbitration, no hardware. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "check3_session.h"
#define READ_ONCE(p) (p)
#define WRITE_ONCE(p,v) ((p) = (v))
#define atomic_fetch_or(mask,ptr) ((void)(*(ptr) |= (mask)))
#define atomic_read_acquire(p) (*(p))
#define I915N_SUBMIT_STOP 0x40000000
struct drm_file { int tag; };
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
	int drm;
	struct i915n_lifetime i915n;
	bool do_release;
};
static struct drm_i915_private dev;
static int cutoffs;
static int lkpi_npe_cutoff(int *drm, uint64_t gen)
{
	assert(drm == &dev.drm && !gen);
	++cutoffs;
	return 0;
}
static int stops, fail, blocked, collections;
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
	assert(!c->session.live && c->lock);
	++collections;
	return 0;
}
static bool i915n_release_blocked(struct drm_i915_private *i)
{ assert(i == &dev); return blocked; }
static int stop(void *arg, struct n150_c3_stop *s)
{
	struct i915n_check3 *c = arg;
	assert(c->lock && dev.i915n.closed && !dev.do_release);
	stops++;
	if (dev.i915n.submission_gate != I915N_SUBMIT_STOP)
		return -EBUSY;
	c->cpu_revoked = true;
	if (fail == 1) return -ETIMEDOUT;
	*s = (struct n150_c3_stop){ .flags = N150_C3_STOP_OK, .idle_generation = 70,
	    .drain_generation = fail == 2 ? 69 : 70 };
	return 0;
}
static const struct n150_check3_ops check3_ops = { .stop = stop };
#include "cancel.h"
static struct i915n_check3 *setup(void)
{
	memset(&dev, 0, sizeof(dev));
	struct i915n_check3 *c = &dev.i915n.check3;
	stops = fail = blocked = collections = 0;
	c->owner = c;
	c->session.last.grant.generation = 70;
	c->session.live = 1;
	dev.do_release = true;
	return c;
}
int main(void)
{
	struct i915n_check3 *c = setup();
	c->owner = NULL;
	assert(i915n_check3_cancel(&dev) == -ENODEV && !dev.i915n.closed);
	c = setup();
	c->lock = 1;
	assert(i915n_check3_cancel(&dev) == -EBUSY && !stops);
	assert(cutoffs == 1 && dev.i915n.closed && !dev.do_release && dev.i915n.submission_gate == I915N_SUBMIT_STOP);
	c->lock = 0;
	assert(!i915n_check3_cancel(&dev) && stops == 1);
	assert(!i915n_check3_cancel(&dev) && stops == 1);
	c = setup();
	c->session.live = 0;
	assert(i915n_check3_cancel(&dev) == -EIO && !stops && dev.i915n.closed);
	c = setup();
	c->stopping = true;
	assert(i915n_check3_cancel(&dev) == -EBUSY && !stops && !collections);
	c = setup();
	dev.i915n.submission_gate = 1;
	assert(i915n_check3_cancel(&dev) == -EBUSY && !collections);
	dev.i915n.submission_gate--;
	assert(!i915n_check3_cancel(&dev) && collections == 1 && c->session.cleanup == -EBUSY);
	for (int i = 0; i < 10; ++i) {
		c = setup();
		assert(!i915n_check3_cancel(&dev));
		switch (i) {
		case 0: c->ctx = c; break;
		case 1: c->obj = c; break;
		case 2: c->rq = c; break;
		case 3: c->timeline = c; break;
		case 4: c->cpu_revoked = false; break;
		case 5: c->session.last.grant.generation = 0; break;
		case 6: c->session.last.stop.reserved = 1; break;
		case 7: c->session.last.stop.idle_generation++; break;
		case 8: c->session.last.stop.drain_generation--; break;
		case 9: blocked = 1; break;
		}
		assert(i915n_check3_cancel(&dev) == -EIO && stops == 1);
	}
	c = setup();
	fail = 1;
	assert(i915n_check3_cancel(&dev) == -ETIMEDOUT && !collections && c->session.live);
	c = setup();
	fail = 2;
	assert(i915n_check3_cancel(&dev) == -EIO && !collections && !c->session.live);
	assert(i915n_check3_cancel(&dev) == -EIO && stops == 1);
	puts("Watchdog: immediate admission cutoff, no BEGIN, contended lock, STOP retry, stale and incomplete release rejected");
}
