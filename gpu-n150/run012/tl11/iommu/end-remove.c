// SPDX-License-Identifier: MIT
/*
 * RAM-only END from outside PCI remove, then cancel from reserved remove.
 * The file, private owner, context and GT are fixtures. The two production
 * STOP functions use the PCI and DRM objects from the joined LinuxKPI test.
 * No job, engine receipt or hardware result is produced here.
 */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include "check3_session.h"
#include "end-remove.h"
#include "receive.h"
extern int lkpi_npe_snapshot_v1(struct drm_device *,
    const struct n150_check3_frame *, int, int, int);
struct lkpi_npe_stage;
extern int lkpi_npe_receipt_v1(struct lkpi_npe_stage *, const void *, unsigned,
    uint64_t, void *, size_t);
#define lkpi_npe_snapshot_v1(d,m,p,c,t) (lkpi_npe_snapshot_v1)((d)->actual,m,p,c,t)
static struct n150_check3_frame accepted;


struct drm_device;
struct pci_dev;
extern bool lkpi_pci_io_closed(struct pci_dev *);
extern bool lkpi_pci_unbind_ok(struct pci_dev *);
extern bool lkpi_pci_busmaster_owned(struct pci_dev *);
extern bool lkpi_pci_busmaster_quarantined(struct pci_dev *);
extern int lkpi_npe_cutoff(struct drm_device *, uint64_t);
extern int lkpi_npe_quiesce(struct drm_device *, uint64_t, uint64_t *, uint64_t *);

typedef uint32_t u32;
struct host_drm {
	struct drm_device *actual;
	struct pci_dev *dev;
};
struct drm_file { void *driver_priv; };
struct i915_gem_context { int refs; };
struct test_owner {
	int (*begin)(struct drm_file *, struct i915_gem_context *, const u32 *,
		     struct n150_c3_grant *);
};
struct i915n_check3 {
	int lock;
	bool stopping, cpu_revoked;
	uint64_t private_epoch;
	struct drm_i915_private *i915;
	const struct test_owner *owner;
	struct drm_file *file;
	struct drm_file *bound_file;
	void *bound_ctx, *bound_owner, *source, *view, *pages, *reservation;
	void *pinned[16], *objects[16];
	void *backing[16], *reservations[16];
	struct { uint64_t address; unsigned handle; } fine, workaround;
	unsigned count;
	struct i915_gem_context *ctx;
	void *obj, *rq, *timeline;
	struct n150_check3_session session;
};
struct i915n_lifetime {
	int submission_gate, tlb_failed;
	bool closed, gem_registered;
	int (*revoke_mappings)(struct host_drm *);
	struct i915n_check3 check3;
};
struct drm_i915_private {
	struct host_drm drm;
	struct i915n_lifetime i915n;
	bool do_release;
};
static struct drm_i915_private gpu;
static struct drm_file client;
static struct i915_gem_context ctx;
static uint64_t epoch;
static int scenario, halts, revokes, snapshots;
static const struct n150_check3_frame end = {
	.version = N150_C3_VERSION, .bytes = sizeof(end), .op = N150_C3_END,
	.id = { 17, 83, 91, 24 }
};

#define READ_ONCE(p) (p)
#define WRITE_ONCE(p,v) ((p) = (v))
#define atomic_fetch_or(mask,ptr) ((void)(*(ptr) |= (mask)))
#define atomic_read_acquire(p) (*(p))
#define atomic_read(p) (*(p))
#define I915N_SUBMIT_STOP 0x40000000
#define to_pci_dev(p) (p)
#define IS_ERR(p) (!(p))
#define PTR_ERR(p) (-ENOENT)
#define lkpi_npe_cutoff(d,g) (lkpi_npe_cutoff)((d)->actual,g)
#define lkpi_npe_quiesce(d,g,i,r) (lkpi_npe_quiesce)((d)->actual,g,i,r)
/* Keep the legacy no-BEGIN TU and this TU separately linked. */
#define i915n_check3_cancel endcase_cancel

static bool mutex_trylock(int *lock)
{
	if (*lock) return false;
	*lock = 1;
	return true;
}
static void mutex_lock(int *lock) { assert(mutex_trylock(lock)); }
static void mutex_unlock(int *lock) { assert(*lock == 1); *lock = 0; }

static struct i915_gem_context *i915_gem_context_lookup(void *p, u32 id)
{
	assert(p == &ctx && id == 31 && !ctx.refs);
	++ctx.refs;
	return &ctx;
}
static bool i915_gem_context_has_full_ppgtt(struct i915_gem_context *c) { return c == &ctx; }
static bool i915_gem_context_is_closed(struct i915_gem_context *c) { return !c->refs; }
static void i915_gem_context_put(struct i915_gem_context *c)
{
	assert(c == &ctx && c->refs == 1 && halts == 1 && revokes == 1);
	assert(lkpi_pci_io_closed(gpu.drm.dev) && lkpi_pci_unbind_ok(gpu.drm.dev));
	--c->refs;
}
static int owner_begin(struct drm_file *f, struct i915_gem_context *c,
		       const u32 *id, struct n150_c3_grant *g)
{
	assert(f == &client && c == &ctx && ctx.refs == 1);
	assert(!memcmp(id, end.id, sizeof(end.id)) && lkpi_pci_busmaster_owned(gpu.drm.dev));
	assert(!snapshots && epoch);
	++snapshots;
	*g = (struct n150_c3_grant){ .owner = 1, .generation = epoch, .context = 31,
	    .domain = 2, .console = 3, .device = 4, .bdf = 0x10,
	    .vendor = 0x8086, .product = 0x46d4, .subvendor = 0x1e50,
	    .subproduct = 0x8039, .flags = N150_C3_GRANT_OK };
	return 0;
}
static const struct test_owner owner = { .begin = owner_begin };
static int revoke(struct host_drm *d)
{
	assert(d == &gpu.drm && !gpu.i915n.check3.lock && gpu.i915n.closed);
	assert(!revokes && !halts && ctx.refs == 1);
	++revokes;
	return 0;
}
static bool check3_quiet(struct i915n_check3 *c)
{
	return c->stopping && c->cpu_revoked;
}
static int check3_halt(struct i915n_check3 *c)
{
	assert(c == &gpu.i915n.check3 && c->stopping && !c->lock && c->cpu_revoked);
	assert(c->session.last.grant.generation == epoch && c->session.live);
	assert(lkpi_pci_busmaster_owned(gpu.drm.dev) && !halts && revokes == 1);
	++halts;
	if (scenario == END_GT_TIMEOUT) return joined_gt_timeout();
	if (scenario == END_TLB_LOST) gpu.i915n.tlb_failed = 1;
	return 0; /* Simulated GT boundary only. Never assign IDLE or DRAIN. */
}
#define i915_request_put(r) abort()
#define intel_timeline_put(t) abort()
#define i915_gem_object_unpin_pages(o) abort()
#define i915_gem_object_put(o) abort()
static int reject_bind(void *c, u32 h, struct n150_c3_binding *b) { abort(); }
static int reject_job(void *c, u32 s, struct n150_c3_job *j) { abort(); }
static int reject_retire(void *c, struct n150_c3_job *j, struct n150_c3_engine *e) { abort(); }
#include "end-stop.h"
static const struct n150_check3_ops check3_ops = {
	.begin = check3_begin, .bind = reject_bind, .job = reject_job,
	.retired = reject_retire, .stop = check3_stop
};
#include "cancel.h"

static int dispatch(struct i915n_check3 *c, struct n150_check3_frame *m)
{
	mutex_lock(&c->lock);
	int err = n150_check3_dispatch(&c->session, m, &check3_ops, c);
	mutex_unlock(&c->lock);
	return err;
}
/* Called inside the real, admitted GEM visitor. */
void start_end_case(struct drm_device *drm, struct pci_dev *pci, uint64_t gen, int which)
{
	gpu = (struct drm_i915_private){ .drm = { drm, pci }, .do_release = true,
	    .i915n = { .gem_registered = true, .revoke_mappings = revoke } };
	epoch = gen;
	scenario = which;
	snapshots = revokes = halts = ctx.refs = 0;
	client.driver_priv = &ctx;
	struct i915n_check3 *c = &gpu.i915n.check3;
	c->i915 = &gpu;
	c->owner = &owner;
	c->file = &client;
	c->private_epoch = gen;
	struct n150_check3_frame m = end;
	m.op = N150_C3_BEGIN;
	m.ctx_id = 31;
	assert(!dispatch(c, &m) && m.grant.generation == gen && snapshots == 1);
	accepted = m;
	assert(c->session.live && ctx.refs == 1 && !gpu.i915n.closed);
}
/* Called after submit returned, outside all PCI reservations. */
int end_before_remove(struct drm_device *drm, uint64_t gen)
{
	struct i915n_check3 *c = &gpu.i915n.check3;
	struct n150_check3_frame m = end;
	assert(drm == gpu.drm.actual && gen == epoch && c->file == &client);
	m.id[1]++;
	assert(dispatch(c, &m) == -EPERM && !revokes && !gpu.i915n.closed);
	m = end;
	int err = dispatch(c, &m);
	assert(err == -EBUSY && !memcmp(&m, &end, sizeof(m)));
	assert(c->session.live && c->session.failed && !c->session.primary);
	assert(c->session.cleanup == err && !c->session.last.stop.flags);
	assert(revokes == 1 && !halts && c->cpu_revoked && !c->stopping);
	assert(c->ctx == &ctx && ctx.refs == 1 && !gpu.do_release && gpu.i915n.closed);
	assert(gpu.i915n.submission_gate == I915N_SUBMIT_STOP && !c->lock);
	return err;
}
/* Called only by LinuxKPI's remove callback on the same held device. */
int retry_end_in_remove(struct drm_device *drm, struct pci_dev *pci, uint64_t gen)
{
	struct i915n_check3 *c = &gpu.i915n.check3;
	assert(drm == gpu.drm.actual && pci == gpu.drm.dev && gen == epoch);
	assert(c->session.live && c->session.cleanup == -EBUSY && ctx.refs == 1);
	if (scenario == END_STALE) ++c->session.last.grant.generation;
	int err = i915n_check3_cancel(&gpu);
	i915n_snapshot_stop(c, err);
	assert(!c->file && !c->lock && !c->stopping && snapshots == 1 && revokes == 1);
	assert(c->session.cleanup == -EBUSY && !c->session.primary);
	const struct n150_c3_stop *stop = &c->session.last.stop;
	if (scenario == END_REMOVE) {
		assert(!err && halts == 1 && !ctx.refs && !c->ctx && !c->session.live);
		assert(stop->flags == N150_C3_STOP_OK && !stop->reserved);
		assert(stop->idle_generation == gen && stop->drain_generation == gen);
		struct n150_check3_frame m = end;
		assert(dispatch(c, &m) == -EPERM && !memcmp(&m, &end, sizeof(m)));
		assert(!i915n_check3_cancel(&gpu) && halts == 1 && revokes == 1);
	} else {
		assert(err == (scenario == END_GT_TIMEOUT ? joined_gt_timeout() : -EIO));
		assert(ctx.refs == 1 && c->ctx == &ctx && halts == (scenario != END_STALE));
		assert(!stop->flags && !stop->idle_generation && !stop->drain_generation);
		assert(c->session.live == (scenario != END_TLB_LOST));
		if (scenario == END_TLB_LOST)
			assert(i915n_check3_cancel(&gpu) == -EIO && halts == 1);
	}
	return err;
}

struct owner_channel { void *stage; const void *console; uint64_t serial; };
static int read_terminal(void *arg, struct n150_receipt *io)
{
	struct owner_channel *q = arg;
	return lkpi_npe_receipt_v1(q->stage, q->console, N150_TAKE, q->serial,
	    io, sizeof(*io));
}

void receive_after_remove(void *stage, const void *console, int release)
{
	struct owner_channel q = {stage, console, 41};
	struct n150_receipt r;
	assert(n150_receive(&accepted, read_terminal, &q, &r) == EAGAIN);
	int seal = lkpi_npe_receipt_v1(stage, console, N150_FINISH, q.serial,
	    &release, sizeof(release));
	if (scenario == END_STALE) {
		assert(seal && n150_receive(&accepted, read_terminal, &q, &r));
		return;
	}
	assert(!seal);
	q.serial++;
	assert(n150_receive(&accepted, read_terminal, &q, &r) == EPERM);
	q.serial--;
	assert(!n150_receive(&accepted, read_terminal, &q, &r));
	assert(!r.primary && r.first_cleanup == EBUSY && r.release_error == release);
	assert(r.frame.op == N150_C3_BEGIN && !r.frame.job.fence);
	if (scenario == END_REMOVE)
		assert(!release && !r.stop_error && n150_stop_valid(&r.frame, epoch));
	else
		assert(release && r.stop_error && !r.frame.stop.flags);
	assert(n150_receive(&accepted, read_terminal, &q, &r) == EPERM);
	assert(halts == 1 && revokes == 1);
}
