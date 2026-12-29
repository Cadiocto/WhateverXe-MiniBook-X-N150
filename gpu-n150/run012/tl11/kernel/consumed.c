// SPDX-License-Identifier: MIT
/* Real BIND, STOP, collect, close and cancellation. Synthetic CPU/PCI callbacks. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "check3_session.h"
typedef uint32_t u32;
#define READ_ONCE(p) (p)
#define WRITE_ONCE(p,v) ((p) = (v))
#define atomic_fetch_or(mask,ptr) ((void)(*(ptr) |= (mask)))
#define atomic_read_acquire(p) (*(p))
enum { I915N_SUBMIT_STOP = 0x40000000, I915N_LIVE = 7 };
struct pci_dev { int tag; };
struct drm_device { struct pci_dev *dev; };
struct drm_file { int tag; };
struct drm_i915_gem_object {
	struct { struct drm_device *dev; unsigned size; } base;
};
struct drm_i915_private;
struct owner {
	bool (*valid)(struct drm_file *, const struct n150_c3_grant *);
	int (*arm)(struct drm_i915_gem_object *, struct n150_c3_binding *);
};
struct i915n_check3 {
	int lock;
	bool stopping, cpu_revoked;
	const struct owner *owner;
	struct drm_i915_private *i915;
	void *ctx, *rq, *timeline;
	struct drm_i915_gem_object *obj;
	struct drm_file *file;
	struct drm_file *bound_file;
	const void *grant_vm, *grant_client;
	void *bound_ctx, *bound_owner, *source, *view, *pages, *reservation;
	void *pinned[16], *objects[16];
	void *backing[16], *reservations[16];
	struct { uint64_t address; unsigned handle; } fine, workaround;
	unsigned count;
	struct n150_check3_session session;
};
struct i915n_lifetime {
	int phase, submission_gate;
	bool closed, gem_registered;
	int (*revoke_mappings)(struct drm_device *);
	struct i915n_check3 check3;
};
struct drm_i915_private {
	struct drm_device drm;
	struct i915n_lifetime i915n;
	bool do_release;
};
static struct drm_i915_private dev;
static struct pci_dev pci;
static struct drm_file file;
static struct drm_i915_gem_object obj;
static int pins, references, contexts, arms, revokes, stops;
static int revoke_status, stop_status, late;
static bool mutex_trylock(int *lock)
{
	if (*lock)
		return false;
	*lock = 1;
	return true;
}
static void mutex_lock(int *p) { assert(mutex_trylock(p)); }
static void mutex_unlock(int *p) { assert(*p == 1); *p = 0; }
#define to_pci_dev(d) (d)
#define i915_gem_object_is_shmem(o) true
#define i915_gem_object_is_userptr(o) false
#define i915_gem_context_is_closed(c) false
#define i915n_memory_closed(d) ((d)->i915n.closed)
#define i915_request_put(rq) assert(0)
#define intel_timeline_put(tl) assert(0)
static bool lkpi_pci_io_closed(struct pci_dev *d) { assert(d == &pci); return late != 1; }
static bool lkpi_pci_unbind_ok(struct pci_dev *d) { assert(d == &pci); return late != 2; }
static bool lkpi_pci_busmaster_quarantined(struct pci_dev *d) { assert(d == &pci); return late == 3; }
static bool lkpi_pci_busmaster_owned(struct pci_dev *d) { assert(d == &pci); return late == 4; }
static bool i915n_release_blocked(struct drm_i915_private *d) { assert(d == &dev); return late == 5; }
static struct drm_i915_gem_object *i915_gem_object_lookup(struct drm_file *f, u32 id)
{
	assert(f == &file && id == 10 && references == 0);
	references++;
	return &obj;
}
static int i915_gem_object_pin_pages_unlocked(struct drm_i915_gem_object *o)
{
	assert(o == &obj && references == 1 && !pins);
	pins++;
	return 0;
}
static void i915_gem_object_unpin_pages(struct drm_i915_gem_object *o)
{
	assert(o == &obj && references == 1 && pins == 1);
	assert(dev.i915n.check3.session.last.stop.flags == N150_C3_STOP_OK);
	pins--;
}
static void i915_gem_object_put(struct drm_i915_gem_object *o)
{
	assert(o == &obj && !pins && references == 1);
	references--;
}
static void i915_gem_context_put(void *ctx)
{
	assert(ctx == &dev && contexts == 1 && !references);
	contexts--;
}
static int check3_close_file(struct drm_i915_private *, struct drm_file *);
static int revoke(struct drm_device *d)
{
	struct i915n_check3 *c = &dev.i915n.check3;
	assert(d == &dev.drm && !c->lock && c->stopping && !c->cpu_revoked);
	assert(dev.i915n.closed && !dev.do_release && !stops);
	assert(dev.i915n.submission_gate == I915N_SUBMIT_STOP);
	assert(check3_close_file(&dev, &file) == -EBUSY);
	revokes++;
	return revoke_status;
}
static bool valid(struct drm_file *f, const struct n150_c3_grant *g)
{
	return f == &file && g->generation == 70;
}
static int arm(struct drm_i915_gem_object *o, struct n150_c3_binding *b)
{
	assert(o == &obj && pins == 1 && !dev.i915n.closed);
	b->arm = ++arms;
	return -ERANGE; /* partial arm still owns the object */
}
static bool removing;
static int lkpi_npe_cutoff(struct drm_device *drm, uint64_t gen)
{
	assert(drm == &dev.drm && (!gen || gen == 70));
	return !gen || removing ? 0 : -EBUSY;
}
static int lkpi_npe_quiesce(struct drm_device *drm, uint64_t gen, uint64_t *idle,
			     uint64_t *drain)
{
	struct drm_i915_private *d = &dev;
	assert(drm == &dev.drm && gen == 70);
	struct i915n_check3 *c = &d->i915n.check3;
	assert(d == &dev && !c->lock && c->stopping && c->cpu_revoked && revokes);
	assert(pins && references && contexts && d->i915n.closed);
	stops++;
	*idle = 70;
	*drain = late == 6 ? 71 : 70;
	return stop_status;
}
static const struct owner authority = { valid, arm };
static const struct n150_check3_ops check3_ops;
/* The engine controller has its own register-level fixture. */
static bool check3_quiet(struct i915n_check3 *c)
{
	return c->stopping && c->cpu_revoked && late != 7;
}
static int check3_halt(struct i915n_check3 *c)
{
	assert(removing && c->stopping && c->cpu_revoked);
	return 0;
}
/* The partial-arm fixture supplies only the visit boundary. The real
 * SG and identity checks run in first/followup and iommu/chain.sh. */
/* The context and its file-private data are exercised by iris/flow.c. */
static bool i915n_check3_origin(const struct i915n_check3 *c)
{ return c->ctx == &dev && c->file == &file; }
static bool i915n_check3_backing(struct i915n_check3 *c, bool bind)
{
	return c->obj == &obj && pins == 1 && bind;
}
#include "consumed.h"
static int begin(void *a, const u32 *b, u32 ctx, struct n150_c3_grant *g)
{ (void)a; (void)b; (void)ctx; (void)g; assert(0); }
static int job(void *a, u32 b, struct n150_c3_job *j)
{ (void)a; (void)b; (void)j; assert(0); }
static int retired(void *a, struct n150_c3_job *j, struct n150_c3_engine *e)
{ (void)a; (void)j; (void)e; assert(0); }
static const struct n150_check3_ops check3_ops = {
	.begin = begin, .bind = check3_bind, .job = job, .retired = retired, .stop = check3_stop,
};
static struct i915n_check3 *partial(void)
{
	struct i915n_check3 *c = &dev.i915n.check3;
	dev = (struct drm_i915_private){ .drm.dev = &pci, .do_release = true,
	    .i915n = { .phase = I915N_LIVE, .gem_registered = true, .revoke_mappings = revoke } };
	obj.base.dev = &dev.drm;
	obj.base.size = 12288;
	contexts = 1;
	pins = references = arms = revokes = stops = late = revoke_status = stop_status = 0;
	c->owner = &authority;
	c->ctx = c->i915 = &dev;
	c->file = &file;
	c->session.spent = c->session.live = 1;
	c->session.last.grant.generation = 70;
	c->session.last.op = N150_C3_BEGIN;
	c->session.last.id[0] = 9;
	struct n150_check3_frame m = { .version = N150_C3_VERSION, .bytes = sizeof(m),
	    .op = N150_C3_BIND, .id = {9}, .handle = 10 };
	mutex_lock(&c->lock);
	assert(n150_check3_dispatch(&c->session, &m, &check3_ops, c) == -ERANGE);
	assert(n150_check3_dispatch(&c->session, &m, &check3_ops, c) == -EPERM);
	mutex_unlock(&c->lock);
	assert(c->obj == &obj && c->session.failed && c->session.primary == -ERANGE);
	assert(arms == 1 && pins == 1 && references == 1 && contexts == 1);
	return c;
}
int main(void)
{
	struct i915n_check3 *c = partial();
	dev.i915n.submission_gate = 1;
	assert(i915n_check3_cancel(&dev) == -EBUSY && !stops && !revokes);
	dev.i915n.submission_gate--;
	revoke_status = -EBUSY;
	assert(i915n_check3_cancel(&dev) == -EBUSY && !stops && revokes == 1);
	revoke_status = 0;
	removing = false;
	assert(i915n_check3_cancel(&dev) == -EBUSY && !stops && revokes);
	removing = true;
	stop_status = -EBUSY;
	assert(i915n_check3_cancel(&dev) == -EBUSY && stops == 1 && revokes == 2);
	stop_status = 0;
	assert(!i915n_check3_cancel(&dev) && stops == 2 && revokes == 2);
	assert(!i915n_check3_cancel(&dev) && stops == 2 && revokes == 2);
	assert(!contexts && !pins && !references && !c->session.live);
	assert(c->session.primary == -ERANGE && c->session.cleanup == -EBUSY);
	puts("Partial arm retained, ticket, revoke and owner busy, exactly one release");
	for (int i = 1; i <= 7; i++) {
		c = partial();
		late = i;
		assert(i915n_check3_cancel(&dev) == -EIO && stops == 1 && revokes == 1);
		assert(c->session.primary == -ERANGE && c->session.cleanup == -EIO);
		assert(!c->session.last.stop.flags && pins && references && contexts);
		late = 0;
		int retry = i915n_check3_cancel(&dev);
		printf("late=%d retry=%d stops=%d pins=%d refs=%d contexts=%d\n",
		    i, retry, stops, pins, references, contexts);
#ifdef BEFORE
		if (i < 6) {
			assert(!retry && stops == 2 && !pins && !references && !contexts);
			continue;
		}
#endif
		assert(retry == -EIO && stops == 1 && !c->session.live);
		assert(pins == 1 && references == 1 && contexts == 1);
	}
	return 0;
}
