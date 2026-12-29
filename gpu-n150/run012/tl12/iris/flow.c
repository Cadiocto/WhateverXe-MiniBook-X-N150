/* SPDX-License-Identifier: MIT
 * Linux host fixture. No DRM device, hardware, Mesa or external evidence.
 * Link the real providers.c and execute the staged i915 methods via a wrapped
 * ioctl. The deliberately synthetic observations below are private to this
 * test binary. Never build it into a driver, client or hardware bundle.
 */
#include <stdarg.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include "mocks.h"
#include "policy.h"

static const char *test;
static u32 fixture_ctx = 88, fixture_target = 41, fixture_signal = DRM_FIXTURE_HANDLE;
static bool baseline;
static int original;
#ifdef TEST_FD
/* Linux only. The local file table identifies the drm_file for our ioctl mock. */
#ifndef F_DUPFD_QUERY
#define F_DUPFD_QUERY 1027
#endif
static int anchor, offered = -1;
static bool foreign_open, alias;
#endif
static unsigned reads, locks, stops, drops, stale, detached, binds;
static struct drm_i915_private d = { .i915n.phase = I915N_LIVE };
static struct i915n_check3 *const state = &d.i915n.check3;
static struct i915_gem_context ctx;
static struct drm_file file = { .valid=true, .driver_priv=&ctx };
static struct drm_file other = { .valid=true, .driver_priv=&ctx };
static struct drm_i915_gem_object obj;
static struct first_id id = { {0x106, 0x234, 0x556, 0x890} };
static u32 words[FIRST_SIZE];

static bool scenario(const char *s) { return !strcmp(test, s); }
static void mutex_lock(struct mutex *lock) { assert(mutex_trylock(lock)); }
static struct i915_gem_context *i915_gem_context_lookup(void *priv, u32 n)
{
	assert(priv == &ctx && n == fixture_ctx && !ctx.refs);
	ctx.refs++;
	return &ctx;
}
static struct drm_i915_gem_object *i915_gem_object_lookup(struct drm_file *f, u32 n)
{
	assert(f == &file && n == fixture_target && !obj.refs);
	obj.refs++;
	return &obj;
}
static int i915_gem_object_pin_pages_unlocked(struct drm_i915_gem_object *o)
{
	assert(o == &obj && !o->pins);
	o->pins++;
	return 0;
}
#ifdef TL13_SHAPE
static int read_window(struct drm_i915_gem_object *,size_t,void *,size_t);
#endif
static int i915_gem_object_read_from_page(struct drm_i915_gem_object *o, size_t off,
    void *block, size_t len)
{
#ifdef TL13_SHAPE
	if (o != &obj) return read_window(o, off, block, len);
#endif
	assert(locks == 1 && o == &obj && o->pins == 1 && o->base.resv->held);
	assert(len == 128 && off == (reads % 96) * len && off + len <= sizeof(words));
	memcpy(block, (char *)words + off, len);
	if (++reads == 192 && scenario("during-read"))
		visitor_epoch++; /* last chunk read, lease lost before publication */
	return 0;
}
static bool borrowed(void)
{
	struct i915n_check3 *c = state;
#ifdef I915N_GRANT_ORIGIN
	if (c->grant_client || c->grant_vm) return true;
#endif
	for (unsigned j = 0; j < I915N_CHECK3_MAX_OBJECTS; j++)
		if (c->pinned[j].vma || c->objects[j] || c->backing[j] || c->reservations[j])
			return true;
	return c->fine.handle || c->fine.address || c->workaround.handle ||
	    c->workaround.address || c->source || c->view || c->reservation || c->pages ||
	    c->count || c->bound_file || c->bound_ctx || c->bound_owner;
}
static void put(int *ref)
{
	assert(state->lock.held && !state->session.live && state->cpu_revoked);
	assert(state->session.last.stop.flags == N150_C3_STOP_OK);
	assert(*ref == 1);
	drops++;
	stale += borrowed();
	--*ref;
}
#undef i915_request_put
#undef i915_gem_object_unpin_pages
#undef i915_gem_object_put
#undef i915_gem_context_put
#undef intel_timeline_put
#define i915_request_put(o) put(&(o)->refs)
#define i915_gem_object_unpin_pages(o) put(&(o)->pins)
#define i915_gem_object_put(o) put(&(o)->refs)
#define i915_gem_context_put(o) put(&(o)->refs)
#define intel_timeline_put(o) put(&(o)->refs)
#define i915_gem_context_has_full_ppgtt(o) ((o)->vm != NULL)
#define i915_gem_object_is_shmem(o) true
#define i915_gem_object_is_userptr(o) false
#define i915_gem_object_has_struct_page(o) true
#define i915_gem_object_trylock(o,ww) (++(o)->base.resv->held == 1)
#define i915_gem_object_unlock(o) assert(--(o)->base.resv->held == 0)
#define dma_resv_test_signaled(r,u) ((r)->held == 1)
#define i915_gem_object_get_page(o,i) ((o)->mm.pages->sgl[i].page)
#define i915n_submission_enter(dev) ((dev) == &d && ++locks == 1)
#define i915n_submission_exit(dev) assert((dev) == &d && --locks == 0)
#define to_i915(devp) ((devp) == &d.drm ? &d : NULL)
#define drm_illumos_ioctl_user_cmd() ((u32)DRM_IOCTL_I915_N150_CHECK3)
#define drm_is_render_client(f) ((f)->valid)
#define ARRAY_SIZE(x) (sizeof(x) / sizeof((x)[0]))
#define IS_ERR(p) (!(p))
#define PTR_ERR(p) (-ENOENT)
#define mb() __sync_synchronize()
typedef unsigned long pgoff_t;

static int check3_stop(void *, struct n150_c3_stop *);
#include "logic.h"

int __wrap_ioctl(int fd, unsigned long cmd, ...)
{
	va_list ap;
	assert(fd != original && fcntl(fd, F_GETFD) == FD_CLOEXEC);
	assert(cmd == DRM_IOCTL_I915_N150_CHECK3);
	va_start(ap, cmd);
	struct n150_check3_frame *m = va_arg(ap, struct n150_check3_frame *);
	va_end(ap);
	assert(m && !memcmp(m->id, id.word, sizeof(id.word)));
	struct drm_file *opened = &file;
#ifdef TEST_FD
	int same = fcntl(anchor, F_DUPFD_QUERY, fd);
	assert(same == 0 || same == 1);
	if (!same) opened = &other;
	if (m->op == N150_C3_END) assert(same);
#endif
	binds += opened == &file && m->op == N150_C3_BIND;
	int ret = n150_check3_ioctl(&d.drm, m, opened);
	assert(!state->lock.held && !locks);
	if (ret < 0) {
		errno = -ret;
		return -1;
	}
	return ret;
}

/* Fake only the output of the Mesa-private function. The actual bridge and
 * the driver must bind this fd, context, handle and signal consistently. */
int n150_iris_check3_v1(unsigned p, unsigned b, void *sync, int *fd,
    u32 *context, u32 *handle, u32 *signal)
{
	assert((!p && !b && !sync) || (p == 10 && b == 11));
	*fd = original;
#ifdef TEST_FD
	if (p && ((sync && strstr(test, "-job")) || (!sync && strstr(test, "-bind")))) {
		alias = !strncmp(test, "alias-", 6);
		offered = alias ? dup(original) : open("/dev/null", O_RDWR);
		assert(offered >= 0 && offered != original);
		if (!strncmp(test, "reuse-", 6)) {
			assert(dup2(offered, original) == original);
			*fd = original;
		} else *fd = offered;
		foreign_open = !alias;
		assert(fcntl(anchor, F_DUPFD_QUERY, *fd) == alias);
	}
#endif
	*context = fixture_ctx + (p && scenario("wrong-ctx"));
	*handle = p ? fixture_target + (sync && scenario("wrong-handle")) : 0;
	*signal = sync ? fixture_signal : 0;
	return 0;
}
static int begin(struct drm_file *f, struct i915_gem_context *context,
    const u32 *nonce, struct n150_c3_grant *g)
{
	assert(f == &file && context == &ctx && !memcmp(nonce, id.word, sizeof(id.word)));
	struct stat attr;
	assert(!fstat(original, &attr) && S_ISCHR(attr.st_mode) && attr.st_rdev);
	*g = (struct n150_c3_grant) { .owner=1, .generation=7, .context=3,
	    .domain=4, .console=5, .device=attr.st_rdev, .bdf=0x10, .vendor=0x8086,
	    .product=0x46d4, .subvendor=0x1e50, .subproduct=0x8039,
	    .flags=N150_C3_GRANT_OK };
	return 0;
}
static int arm(struct drm_i915_gem_object *o, struct n150_c3_binding *b)
{
	assert(o == &obj && o->pins == 1 && state->bound_file == &file);
	*b = (struct n150_c3_binding) { .gem=9, .arm=8, .bytes=12288,
	    .offset=4096, .range=4096 };
	return 0;
}
static int observation(struct i915_request *rq, struct drm_i915_gem_object *o,
    struct n150_c3_engine *e)
{
	assert(rq && o == &obj && !observations);
	if (scenario("no-observer"))
		return observe(rq, o, e);
	observations++;
	e->dispatches = scenario("duplicate") ? 2 : 1;
	e->flags = N150_C3_EXEC_OK;
	if (scenario("reset"))
		d.gpu_error.resets++;
	return 0;
}
/* Inject STOP conditions at the callback boundary. Real hardware shutdown
 * and its receipt are covered separately by the TL11 kernel/IMMU suites. */
static int check3_stop(void *arg, struct n150_c3_stop *s)
{
	struct i915n_check3 *c = arg;
	assert(c == state && c->lock.held && c->session.failed && !drops);
	stops++;
	if (scenario("missing-drain"))
		return -ETIMEDOUT;
	assert(stops == 1);
	if (scenario("fixture") || scenario("foreign")) {
		c->stopping = true;
		mutex_unlock(&c->lock);
		assert(check3_close_file(&d, &other) < 0);
		assert(c->file == &file && c->bound_file == &file);
		if (scenario("fixture")) {
			assert(check3_close_file(&d, &file) < 0);
			assert(!c->file);
			detached = !!c->bound_file;
			assert(detached == baseline);
		}
		mutex_lock(&c->lock);
		c->stopping = false;
	}
	d.drm.dev = true;
	d.blocked = scenario("blocked");
	c->cpu_revoked = true;
	*s = (struct n150_c3_stop) { .flags=N150_C3_STOP_OK,
	    .idle_generation=7, .drain_generation=7 + scenario("bad-generation") };
	return 0;
}

#ifdef TL13_SHAPE
#include "../../tl13/iris/shape.h"
#endif

int main(int argc, char **argv)
{
	assert(argc == 2 || argc == 3);
	test = argv[1];
	baseline = argc == 3 && !strcmp(argv[2], "--baseline");
	original = open("/dev/null", O_RDWR);
	assert(original >= 0);
#ifdef TEST_FD
	anchor = dup(original);
	assert(anchor >= 0 && fcntl(anchor, F_DUPFD_QUERY, original)==1);
#endif
	struct i915n_check3 *c = state;
	struct drm_i915_gem_object code = { .pins = 1, .refs = 1, .base.size = 65536 };
	struct i915n_check3_owner ops = { .valid = valid, .verify = verify,
	    .observe = observation, .arm = arm, .begin = begin };
	struct intel_gt gt = {0};
	struct intel_engine_cs engine = { .gt = &gt, .class = RENDER_CLASS };
	struct intel_timeline timeline = {0};
	struct intel_context ce = { .vm = &ctx };
	struct i915_request rq = {
		.i915 = &d, .engine = &engine, .timeline = &timeline, .context = &ce,
		.fence = { .context = 14, .seqno = 15 }
	};
	gt.engine[RCS0] = &engine;
	d.gt[0] = &gt;
	c->i915 = &d;
	c->private_epoch = 7;
	c->owner = &ops;
	#include "topology.h"
#ifdef TL13_SHAPE
	assert(argc == 3 && !baseline);
	load_shape(argv[2], &eb);
	ops.verify = model_verify;
#endif
	struct first_ticket t;
	struct first_stop result;
	struct first_binding b;
	struct first_submission j;
	struct first_engine e;
	assert(!first_npe_begin(&id, &t) && valid_ticket(&t, &id));
	for (unsigned k = 0; k < FIRST_SIZE; ++k)
		words[k] = seed_word(&id, k);
	if (scenario("prewritten")) words[FIRST_TARGET] ^= UINT32_C(0x9e3779b9);
	if (scenario("bad-page")) pages[1].pa += 4096;
	int error = first_iris_bind(10, 11, &b);
#ifdef TEST_FD
	if (strstr(test, "-bind")) {
#ifdef PRIOR_FD
		assert(!error == !strncmp(test, "reuse-", 6));
#else
		assert(!error == alias);
		if (foreign_open) assert(error == EPERM && state->file == &file);
#endif
		printf("%s %s result=%d ", test, foreign_open ? "distinct" : "same", error);
		if (error) goto finish;
	}
#endif
	if (scenario("wrong-ctx") || scenario("bad-page") || scenario("prewritten")) {
		assert(error && binds == !scenario("wrong-ctx"));
		goto finish;
	}
	assert(!error && valid_binding(&t, 11, &b) && reads == 96);
	assert(!add_fence_array(&eb));
#ifdef TL13_SHAPE
	if (!replay_shape(&eb, &rq))
		goto finish;
#else
	if (scenario("same-size")) {
		struct drm_i915_gem_object other_obj = obj;
		vma[1].obj = &other_obj;
		assert(i915n_check3_claim(&eb) || i915n_check3_capture(&eb));
		vma[1].obj = &obj;
		assert(!verifications && !c->rq);
		goto finish;
	}
	assert(!i915n_check3_claim(&eb) && !i915n_check3_capture(&eb));
	assert(!i915n_check3_preemit(&eb, &rq, vma, 64));
#endif
	assert(rq.refs == 1 && timeline.refs == 1 && verifications == 1);
	rq.timeline = NULL;
	struct dma_fence swapped = rq.fence;
	so.f = scenario("swapped-fence") ? &swapped : &rq.fence;
	error = first_iris_submission(&d, &j);
#ifdef TEST_FD
	if (strstr(test, "-job")) {
#ifdef PRIOR_FD
		assert(!error == !strncmp(test, "reuse-", 6));
#else
		assert(!error == alias);
		if (foreign_open) assert(error == EPERM && state->file == &file);
#endif
		printf("%s %s result=%d ", test, foreign_open ? "distinct" : "same", error);
		if (error) goto finish;
	}
#endif
	assert(!swapped.refs && !rq.fence.refs);
	if (scenario("wrong-handle") || scenario("swapped-fence")) {
		assert(error && !observations);
		goto finish;
	}
	assert(!error && valid_submission(&b, &j));
	assert(first_rcs_retired(&e) == EAGAIN && !observations);
	rq.fence.status = 1;
	rq.i915n_hw_retired = 1;
	/* CPU mutation of a private fixture only. Never publish as a capture. */
	if (!scenario("missing-store")) words[FIRST_TARGET] ^= UINT32_C(0x9e3779b9);
	if (scenario("low-canary")) words[0]++;
	if (scenario("high-canary")) words[FIRST_SIZE-1]++;
	if (scenario("stale-result")) words[FIRST_TARGET] ^= 1;
	error = first_rcs_retired(&e);
	if (scenario("no-observer") || scenario("duplicate") || scenario("reset") ||
	    scenario("during-read") || scenario("stale-result") || scenario("missing-store") ||
	    scenario("low-canary") || scenario("high-canary")) {
		assert(error && !drops && first_rcs_retired(&e) == EINVAL);
	} else {
		assert(!error && valid_engine(&b, &j, &e) && reads == 192 &&
		    observations == 1 && !mismatches(&id, words));
	}
finish:
	assert(!drops && check3_collect(c) && !drops && !c->lock.held);
	error = first_npe_end(&id, &result);
	assert(stops == 1 && first_npe_end(&id, &result) == EPERM);
	if (scenario("missing-drain") || scenario("blocked") || scenario("bad-generation")) {
		assert(error && !drops && ctx.refs && obj.pins && timeline.refs && rq.refs);
		assert(check3_collect(c) && !drops);
	} else {
		assert(!error && valid_stop(&t, &result));
		assert(!ctx.refs && !obj.refs && !obj.pins && !timeline.refs && !rq.refs);
		assert(drops == 1 + 2 * binds + 2 * verifications);
		assert(!check3_collect(c) && !check3_collect(c));
		if (!baseline) assert(!stale && !borrowed() && !detached);
		else if (scenario("fixture")) assert(stale && detached);
	}
	if (eb.fences) {
		drm_syncobj_put(&so);
		free(eb.fences);
	}
	assert(!so.refs && code.refs == 1 && code.pins == 1);
#ifdef TEST_FD
	assert(offered >= 0 && !close(offered) && !close(anchor));
#endif
	assert(!close(original));
	printf("RAM %s reads=%u drops=%u stale=%u detached=%u stop_errno=%d\n",
	    test, reads, drops, stale, detached, error);
}
