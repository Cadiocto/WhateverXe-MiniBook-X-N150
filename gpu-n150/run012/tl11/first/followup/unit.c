/* SPDX-License-Identifier: MIT
 * Linux host only. No device, ioctls, queue, GPU or dispatch receipt.
 * Exercise i915 logic extracted by check.sh, including copying the
 * actual UAPI fence array. All foreign operations are fixture counters. */
#include <assert.h>
#include <limits.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define __user
#include "i915_drm.h"
typedef uint32_t u32;
typedef uint64_t u64;
#include "i915n_check3.h"

enum { RCS0, RENDER_CLASS, I915_VMA_LOCAL_BIND, I915N_LIVE };
struct drm_file { bool valid; void *driver_priv; };
struct i915_gem_context { bool closed; int refs; void *vm, *file_priv; };
struct dma_resv { int held; };
struct drm_gem_object { void *dev; u64 size; struct dma_resv *resv; };
struct test_page { uintptr_t va; u64 pa; };
struct scatterlist {
	u64 addr, bytes;
	unsigned length, offset;
	struct test_page *page;
	bool last, chain;
	void *lkpi_buf;
};
#define sg_is_last(s) ((s)->last)
#define sg_is_chain(s) ((s)->chain)
#define sg_page(s) ((s)->page)
#define page_address(p) ((p)->va)
#define page_to_phys(p) ((p)->pa)
struct sg_table { struct scatterlist *sgl; unsigned int nents, orig_nents; void *lkpi_dma; };
/* Synthetic, deliberately non-contiguous CPU pages in the host tests. */
static void fixture_sg(struct sg_table *t, unsigned n, unsigned off)
{
	static struct test_page pages[2048];
	static struct scatterlist entries[2048];

	assert(n && off < 2048 && n <= 2048-off);
	for (unsigned j = 0; j < n; ++j) {
		unsigned i = off + j;
		pages[i] = (struct test_page){0x2000000 + i*4096, 0x3000000 + i*8192};
		entries[i] = (struct scatterlist){ .addr=0x400000 + i*4096, .bytes=4096,
		    .length=4096, .page=&pages[i], .last=j+1 == n };
	}
	*t = (struct sg_table){ entries+off, n, n, NULL };
}

struct i915_vma_resource {
	void *vm;
	u64 start, vma_size;
	struct { bool readonly; struct sg_table *pages; } bi;
};
#define i915_gem_object_has_pinned_pages(o) ((o)->pins)
#define IS_ERR_OR_NULL(s) (!(s))
#define for_each_sg(head,sg,count,i) for ((sg)=(head),(i)=0;(i)<(count);++(i),++(sg))
#define sg_dma_len(s) ((s)->bytes)
#define sg_dma_address(s) ((s)->addr)
static struct drm_gem_object source;
static u64 visitor_epoch = 7;
static int lkpi_npe_gem_current(void *p, struct drm_gem_object **obj, struct dma_resv **r,
    u64 *dma, size_t *bytes, u64 *epoch, uintptr_t kva, const u64 *pa)
{
	if (kva != 0x1000000 || pa[0] != 0x600000 || pa[1] != 0x911000 ||
	    pa[2] != 0xc22000)
		return 1;
	*obj = &source;
	*r = source.resv;
	*dma = 0x200000;
	*bytes = source.size;
	*epoch = visitor_epoch;
	return p != source.dev;
}
struct drm_i915_gem_object { int refs, pins; struct drm_gem_object base; struct { struct sg_table *pages; } mm; };
struct intel_timeline { int refs; u64 fence_context; };
struct i915_gpu_error { u32 resets, engine_resets; };
struct intel_gt {
	struct intel_engine_cs *engine[1];
	struct { u32 flags; } reset;
};
struct intel_engine_cs { struct intel_gt *gt; u32 id, class, instance; };
struct dma_fence { u64 context, seqno; int error, refs, status; };
struct drm_syncobj { u32 id; int refs; struct dma_fence *f; };
struct intel_context {
	void *vm;
	struct intel_engine_cs *engine;
	struct intel_timeline *timeline;
	struct i915_gem_context *gem_context;
};
struct i915_request {
	struct dma_fence fence;
	struct intel_engine_cs *engine;
	struct intel_context *context;
	struct i915_vma_resource *batch_res;
	struct intel_timeline *timeline;
	struct drm_i915_private *i915;
	int refs, i915n_hw_retired;
};
struct drm_i915_private {
	struct { struct i915n_check3 check3; int phase; } i915n;
	struct intel_gt *gt[1];
	struct i915_gpu_error gpu_error;
	struct { bool dev; } drm;
	bool closed, blocked;
};
struct eb_fence {
	struct drm_syncobj *syncobj;
	struct dma_fence *dma_fence;
	u64 value;
	void *chain_fence;
};
struct i915_vma { void *vm; struct drm_i915_gem_object *obj; u64 size; bool bound, pinned; u64 offset; struct i915_vma_resource *resource; struct sg_table *pages; };
struct eb_vma { struct i915_vma *vma; struct drm_i915_gem_exec_object2 *exec; u32 flags; };
struct i915_execbuffer {
	struct i915n_sg_page *i915n_pages;
	u32 i915n_npages;
	/* Private, borrowed only under execbuffer pins and the timeline lock. */
	struct intel_context *i915n_ce;
	struct intel_timeline *i915n_tl;
	struct i915_vma_resource *i915n_res[I915N_CHECK3_MAX_OBJECTS];
	struct intel_context *context;
	struct drm_i915_private *i915;
	struct drm_file *file;
	struct drm_i915_gem_execbuffer2 *args;
	struct drm_i915_gem_exec_object2 *exec;
	struct eb_vma *vma, *batches[1];
	struct eb_fence *fences;
	unsigned long num_fences;
	u32 i915n_signal_handle;
	struct i915_gem_context *gem_context;
	struct i915_request *requests[1];
	unsigned int num_batches;
	void *composite_fence, *trampoline;
	u32 batch_start_offset;
	u64 batch_len[1];
};

#define rcu_access_pointer(p) (p)
#define READ_ONCE(v) (v)
#define atomic_read_acquire(v) (*(v))
#define DRM_FIXTURE_HANDLE 19
#define drm_dbg(...) ((void)0)
#define u64_to_user_ptr(v) ((void *)(uintptr_t)(v))
#define access_ok(p,n) ((p) != NULL && (n) > 0)
#define krealloc(p,n,flags) realloc((p),(n))
#define min_t(t,x,y) ((t)(x) < (t)(y) ? (t)(x) : (t)(y))
#define ARCH_KMALLOC_MINALIGN 8
#define BUILD_BUG_ON(x) _Static_assert(!(x), #x)
#define ptr_pack_bits(p,f,n) ((struct drm_syncobj *)((uintptr_t)(p)|(f)))
#define __copy_from_user(d,s,n) (memcpy((d),(s),(n)),0)
#define i915n_memory_closed(d) ((d)->closed)
#define i915n_release_blocked(d) ((d)->blocked)
#define i915_gem_context_is_closed(ctx) ((ctx)->closed)
#define is_batch_buffer(eb,i) ((i) < (eb)->num_batches)
#define i915_vma_offset(v) ((v)->offset)
#define i915_vma_is_pinned(v) ((v)->pinned)
#define i915_vma_is_bound(v,f) ((v)->bound)
#define i915_request_timeline(rq) ((rq)->timeline)
#define i915_reset_count(e) ((e)->resets)
#define i915_reset_engine_count(e,x) ((e)->engine_resets)
#define dma_fence_get_status(f) ((f)->status)
#define to_pci_dev(x) (x)
#define lkpi_pci_io_closed(x) (x)
#define i915_gem_object_unpin_pages(o) (--(o)->pins)
#define i915_gem_object_put(o) (--(o)->refs)
#define i915_gem_context_put(o) (--(o)->refs)
#define intel_timeline_put(t) (--(t)->refs)
#define i915_request_put(q) (--(q)->refs)
static bool mutex_trylock(struct mutex *m)
{
	if (m->held)
		return false;
	m->held = 1;
	return true;
}
static void mutex_unlock(struct mutex *m) { assert(m->held); m->held = 0; }
static struct intel_timeline *intel_timeline_get(struct intel_timeline *t)
{
	t->refs++;
	return t;
}
static struct i915_request *i915_request_get(struct i915_request *q)
{
	q->refs++;
	return q;
}
static struct drm_syncobj so;
static struct drm_syncobj *drm_syncobj_find(struct drm_file *file, u32 id)
{
	assert(file);
	if (id != so.id)
		return NULL;
	so.refs++;
	return &so;
}
static struct dma_fence *drm_syncobj_fence_get(struct drm_syncobj *s)
{
	if (s->f)
		s->f->refs++;
	return s->f;
}
static void dma_fence_put(struct dma_fence *f) { if (f) f->refs--; }
static void drm_syncobj_put(struct drm_syncobj *s) { s->refs--; }

static unsigned int kicks, observations, verifications;
static void intel_engine_add_retire(struct intel_engine_cs *e, struct intel_timeline *t)
{
	assert(e && t && t->refs == 1);
	kicks++;
}
static struct test_page *change_on_validate, *change_on_observe;
static bool defer_until_valid;
static bool valid(struct drm_file *file, const struct n150_c3_grant *g)
{
	if (change_on_validate)
		change_on_validate->pa += 4096;
	return file->valid && g->generation == 7;
}
static int verify(struct i915_request *rq, struct i915_vma *batch, u32 off,
    u64 len, struct i915_vma *target, const struct i915n_check3_span *spans,
    u32 count, struct i915n_check3_proof *proof)
{
	assert(rq && !off && len == 64 && target != batch);
	assert(count == 2 && spans[0].vma == batch && !spans[0].write &&
	    spans[0].size == 65536 && spans[1].vma == target &&
	    spans[1].write && spans[1].start == 65536 && spans[1].size == 12288);
	verifications++;
	proof->fence = 97;
	proof->store = 65536 + 1535 * 4;
	return 0;
}
static int observe(struct i915_request *rq, struct drm_i915_gem_object *o,
    struct n150_c3_engine *e)
{
	assert(rq && o && e);
	if (change_on_observe) {
		if (defer_until_valid)
			change_on_validate = change_on_observe;
		else
			change_on_observe->pa += 4096;
		return 0; /* exercise only the postcondition */
	}
	observations++;
	/* No hardware evidence can be supplied by this fixture. */
	return -ENODATA;
}
#define __illumos__ 1
#define IMMU_NPE_RETIRE 1
#ifndef CHECK3_QUALIFICATION
#define i915_gem_object_is_shmem(o) true
#define i915_gem_object_is_userptr(o) false
#define i915_gem_object_has_struct_page(o) true
/* This two-BO unit never supplies indirect state. */
#define i915_gem_object_read_from_page(o,off,dst,n) (abort(), -EIO)
#endif
#include "extracted.h"
#include "record.h"

int main(int argc, char **argv)
{
	struct drm_i915_private d = { .i915n.phase = I915N_LIVE };
	struct i915n_check3 *c = &d.i915n.check3;
	struct drm_file file = { .valid = true };
	struct i915_gem_context ctx = { .refs = 1 };
	struct drm_i915_gem_object obj = { .pins = 1, .refs = 1, .base.size = 12288 };
	struct drm_i915_gem_object code = { .pins = 1, .refs = 1, .base.size = 65536 };
	struct i915n_check3_owner ops = { .valid = valid, .verify = verify, .observe = observe };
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
	c->ctx = &ctx;
#ifdef I915N_GRANT_ORIGIN
	c->grant_vm = &ctx;
	c->grant_client = &ctx;
#endif
	c->obj = &obj;
	c->file = &file;
	c->session.live = 1;
	c->session.last.op = N150_C3_BIND;
	c->session.last.grant.generation = 7;
	c->session.last.ctx_id = 88;
	c->session.last.handle = 41;
	so.id = DRM_FIXTURE_HANDLE;
	struct drm_i915_gem_exec_fence signal = { .handle = so.id, .flags = I915_EXEC_FENCE_SIGNAL };
	const u64 pinned = EXEC_OBJECT_PINNED | EXEC_OBJECT_SUPPORTS_48B_ADDRESS | EXEC_OBJECT_ASYNC;
	struct drm_i915_gem_exec_object2 bo[2] = {
		{ .handle = 40, .flags = pinned | EXEC_OBJECT_CAPTURE },
		{ .handle = 41, .offset = 65536, .flags = pinned | EXEC_OBJECT_WRITE }
	};
	struct drm_i915_gem_execbuffer2 a = {
		.flags = I915_EXEC_NO_RELOC | I915_EXEC_BATCH_FIRST | I915_EXEC_RENDER |
		    I915_EXEC_HANDLE_LUT | I915_EXEC_FENCE_ARRAY,
		.buffer_count = 2, .batch_len = 64, .rsvd1 = 88,
		.num_cliprects = 1, .cliprects_ptr = (uintptr_t)&signal
	};
	struct i915_vma vma[2] = {{ .vm = &ctx, .size = 65536, .bound = true, .obj = &code, .pinned = true },
	    { .vm = &ctx, .size = 12288, .bound = true, .obj = &obj, .pinned = true, .offset = 65536 }};
	struct eb_vma ev[2] = {{ &vma[0], &bo[0], bo[0].flags }, { &vma[1], &bo[1], bo[1].flags }};
	struct i915_execbuffer eb = {
		.i915 = &d, .file = &file, .args = &a, .exec = bo, .gem_context = &ctx,
		.vma = ev, .batches = { ev }, .requests = { &rq }, .num_batches = 1,
		.batch_len = { 64 }
	};
	assert(!i915n_check3_claim(&eb)); /* unreserved driver is unchanged */
	assert(!i915n_check3_capture(&eb));
	assert(!i915n_check3_preemit(&eb, &rq, vma, 64));
	assert(!c->rq && !c->emitted && !c->session.failed);
	c->private_epoch = 7;
	assert(i915n_check3_claim(&eb) == -EPERM);
	assert(i915n_check3_capture(&eb) == -EPERM);
	assert(!c->signal_handle && !c->rq && !c->emitted && !c->lock.held);
	c->owner = &ops;
	ce.engine = &engine;
	ce.timeline = &timeline;
	ce.gem_context = &ctx;
	eb.context = &ce;
	timeline.fence_context = rq.fence.context;
	ctx.vm = &ctx;
	ctx.file_priv = file.driver_priv = &ctx;
	struct dma_resv resv = {0};
	struct test_page pages[3];
	struct scatterlist sg[3];
	for (int k = 0; k < 3; k++) {
		pages[k] = (struct test_page){0x1000000 + k*4096, 0x600000 + k*0x311000};
		sg[k] = (struct scatterlist){ .addr=0x200000 + k*4096, .bytes=4096,
			.length=4096, .page=&pages[k], .last=k == 2 };
	}
	struct sg_table st = { sg, 3, 3, NULL };
	struct i915_vma_resource resource = {
		.vm=&ctx, .start=65536, .vma_size=12288, .bi.pages=&st
	};
	source = (struct drm_gem_object){ &d.drm, 12288, &resv };
	obj.base = source;
	obj.mm.pages = &st;
	struct dma_resv code_resv = {0};
	struct sg_table code_pages = {0};
	fixture_sg(&code_pages, 16, 1536);
#ifdef I915N_SG_LIMIT
	static struct i915n_sg_page snapshot[I915N_SG_LIMIT];
	eb.i915n_pages = snapshot;
#endif
	struct i915_vma_resource code_resource = {
		.vm=&ctx, .vma_size=65536, .bi.pages=&code_pages
	};
	code.base.dev = &d.drm;
	code.base.resv = &code_resv;
	code.mm.pages = vma[0].pages = &code_pages;
	rq.batch_res = vma[0].resource = &code_resource;
	vma[1].resource = &resource;
	vma[1].pages = &st;
	assert(i915n_check3_backing(c, true));
	assert(!i915n_check3_backing(c, true));
	assert(argc == 1 || argc == 2);
	if (argc == 2) {
#ifdef I915N_SG_LIMIT
		replay_iris(argv[1], eb, true);
#endif
		replay_iris(argv[1], eb, false);
	}
	assert(!add_fence_array(&eb));
	assert(so.refs == 1 && eb.i915n_signal_handle == so.id);
	signal.handle++; /* must not be re-read after copyin */
	unsigned int rejected = 0;
#define REFUSE(field, value) do { \
	__typeof__(field) save = (field); \
	(field) = (value); \
	assert(i915n_check3_claim(&eb) == -EPERM); \
	assert(!c->signal_handle && !c->lock.held && !c->rq); \
	(field) = save; rejected++; \
} while (0)
	REFUSE(c->stopping, true);
	REFUSE(file.valid, false);
	REFUSE(c->session.failed, 1);
	REFUSE(c->session.live, 0);
	REFUSE(c->session.last.op, N150_C3_JOB);
	REFUSE(eb.file, NULL);
	REFUSE(eb.gem_context, NULL);
	REFUSE(eb.i915n_signal_handle, 0);
	REFUSE(eb.num_fences, 2);
	REFUSE(eb.fences->dma_fence, &rq.fence);
	REFUSE(eb.fences->chain_fence, c);
	REFUSE(eb.fences->value, 1);
	REFUSE(d.closed, true);
	REFUSE(a.flags, a.flags | I915_EXEC_SECURE);
	REFUSE(a.flags, a.flags & ~I915_EXEC_NO_RELOC);
	REFUSE(a.flags, a.flags ^ I915_EXEC_RENDER);
	REFUSE(a.rsvd1, 87);
	REFUSE(a.batch_start_offset, 8);
	REFUSE(a.batch_len, 0);
	REFUSE(a.buffer_count, 1);
	REFUSE(a.buffer_count, 17);
	REFUSE(bo[0].flags, pinned | EXEC_OBJECT_WRITE);
	REFUSE(bo[1].flags, pinned);
	REFUSE(bo[1].flags, EXEC_OBJECT_WRITE);
	REFUSE(bo[1].handle, 42);
	REFUSE(bo[1].relocation_count, 1);
	REFUSE(bo[1].relocs_ptr, 1);
	c->lock.held = 1;
	assert(i915n_check3_claim(&eb) == -EBUSY);
	c->lock.held = 0;
	assert(!i915n_check3_claim(&eb));
	assert(c->signal_handle == so.id);
	assert(i915n_check3_claim(&eb) == -EPERM);
	eb.i915n_signal_handle++;
	assert(i915n_check3_capture(&eb) == -EPERM);
	assert(c->session.failed && !c->timeline && !verifications);
	c->session.failed = 0; /* reset only the fixture for a fresh case */
	c->session.primary = 0;
	eb.i915n_signal_handle--;
#define INVALID(expr,val) do { \
	__typeof__(expr) oldval = (expr); (expr) = (val); \
	assert(i915n_check3_capture(&eb) == -EPERM); \
	assert(c->session.failed && !c->timeline && !verifications); \
	c->session.failed = 0; c->session.primary = 0; (expr) = oldval; \
} while (0)
	INVALID(vma[0].bound, false);
	INVALID(vma[1].pinned, false);
	INVALID(vma[0].vm, &file);
	INVALID(vma[0].obj, NULL);
	INVALID(bo[0].handle, 41);
	INVALID(bo[0].offset, 4096);
	INVALID(vma[0].size, 0);
	INVALID(code.base.size, 4096);
	INVALID(ev[0].exec, &bo[1]);
	INVALID(ev[1].flags, pinned);
	INVALID(eb.batch_len[0], 32);
	INVALID(eb.batch_start_offset, 8);
	for (int k = 0; k < 4; ++k) {
		u64 bad[] = {61440, 65537, (1ULL<<48)-4096, 1ULL<<48};
		bo[1].offset = bad[k];
		INVALID(vma[1].offset, bad[k]);
	}
	bo[1].offset = 65536;
	puts("16 CHECK-3 range and VMA changes refused before verification");
#undef INVALID
	assert(!i915n_check3_capture(&eb));
	assert(verifications == 1 && timeline.refs == 1 && rq.refs == 1);
	assert(c->timeline == &timeline && c->rq == &rq);
	struct drm_i915_gem_object twin = obj;
#define REFUSE_EMIT(x,y) do { __typeof__(x) saved = (x); (x) = (y); \
	assert(i915n_check3_preemit(&eb,&rq,vma,64) == -EIO && c->session.failed && !c->emitted); \
	(x) = saved; c->session.failed = 0; c->session.primary = 0; } while (0)
	REFUSE_EMIT(visitor_epoch, 8);
	REFUSE_EMIT(c->private_epoch, 8);
	REFUSE_EMIT(c->source, &obj.base);
	REFUSE_EMIT(obj.base.resv, NULL);
	REFUSE_EMIT(sg[1].addr, 0x200000);
	REFUSE_EMIT(sg[0].bytes, 8192);
	REFUSE_EMIT(st.nents, 1);
	REFUSE_EMIT(st.orig_nents, 2);
	REFUSE_EMIT(st.lkpi_dma, &d);
	REFUSE_EMIT(sg[1].page, NULL);
	REFUSE_EMIT(sg[1].offset, 1);
	REFUSE_EMIT(sg[1].length, 8192);
	REFUSE_EMIT(sg[1].lkpi_buf, &file);
	REFUSE_EMIT(sg[2].last, false);
	REFUSE_EMIT(sg[1].last, true);
	REFUSE_EMIT(sg[0].chain, true);
	REFUSE_EMIT(pages[1].pa, pages[0].pa);
	REFUSE_EMIT(pages[2].pa, 1ULL << 46);
	for (int k = 0; k < 3; k++) {
		REFUSE_EMIT(pages[k].pa, pages[k].pa + 4096);
		REFUSE_EMIT(pages[k].va, pages[k].va + 4096);
	}
	REFUSE_EMIT(vma[1].obj, &twin);
	REFUSE_EMIT(resource.start, 69632);
	REFUSE_EMIT(resource.bi.pages, NULL);
	REFUSE_EMIT(resource.bi.readonly, true);
	REFUSE_EMIT(resource.vm, &file);
	REFUSE_EMIT(c->store, 65536+1534*4);
	REFUSE_EMIT(c->store, 0x200000+1535*4);
	REFUSE_EMIT(ce.vm, &file);
	REFUSE_EMIT(c->fence_seq, 19);
	REFUSE_EMIT(vma[0].offset, 4096);
	REFUSE_EMIT(bo[1].offset, 69632);
	REFUSE_EMIT(d.gpu_error.engine_resets, 1);
	REFUSE_EMIT(d.closed, true);
	REFUSE_EMIT(c->bound_owner, NULL);
	for (int k = 0; k < 3; k++) {
		u64 saved_pa = pages[k].pa;

		change_on_validate = &pages[k];
		assert(i915n_check3_preemit(&eb, &rq, vma, 64) == -EIO);
		assert(pages[k].pa == saved_pa + 4096 && !c->emitted &&
		    c->session.failed && c->session.primary == -EIO && !c->lock.held);
		assert(timeline.refs == 1 && rq.refs == 1 && obj.pins == 1);
		pages[k].pa = saved_pa;
		change_on_validate = NULL;
		c->session.failed = 0;
		c->session.primary = 0;
	}
	REFUSE_EMIT(c->owner, NULL);
#undef REFUSE_EMIT
	assert(!i915n_check3_preemit(&eb,&rq,vma,64));
	assert(i915n_check3_preemit(&eb,&rq,vma,64) == -EIO && c->session.failed);
	c->session.failed=0; c->session.primary=0;
	puts("CHECK-3 visitor, DMA and VMA identity: changes in valid on all 3 pages and duplicate emission refused");
	rq.timeline = NULL; /* outside construction it must never be touched */
	struct n150_c3_job j = {0};
	struct n150_c3_engine e = {0};
	so.f = &rq.fence;
	assert(check3_job(c, so.id + 1, &j) == -EIO);
	struct dma_fence other = rq.fence;
	so.f = &other;
	assert(check3_job(c, so.id, &j) == -EINVAL);
	so.f = &rq.fence;
	assert(!check3_job(c, so.id, &j));
	assert(!rq.fence.refs && !other.refs && so.refs == 1);
	assert(j.timeline == 14 && j.seqno == 15 && j.fence == 97);
	/* Neither the GL fine fence nor software signaling certifies
	 * retirement. The worker must be kicked in both cases. */
	assert(!rq.fence.status && !kicks && !observations);
	assert(check3_retired(c, &j, &e) == -EAGAIN && kicks == 1);
	rq.fence.status = 1;
	assert(check3_retired(c, &j, &e) == -EAGAIN && kicks == 2);
	assert(!observations && !rq.i915n_hw_retired);
	d.closed = true;
	assert(check3_retired(c, &j, &e) == -EIO && kicks == 2);
	d.closed = false;
	rq.fence.error = -EIO;
	assert(check3_job(c, so.id, &j) == -EIO);
	assert(check3_retired(c, &j, &e) == -EIO && kicks == 2);
	rq.fence.error = 0;
	rq.i915n_hw_retired = 1;
	assert(check3_readback_valid(c, true));
	d.gpu_error.engine_resets++;
	assert(!check3_readback_valid(c, true));
	assert(check3_retired(c, &j, &e) == -EIO && !observations);
	d.gpu_error.engine_resets--;
	for (int k = 0; k < 3; k++) {
		u64 saved_pa = pages[k].pa;

		for (int after = 0; after <= 1; after++) {
			struct n150_c3_job result = {0};

			defer_until_valid = after != 0;
			change_on_observe = &pages[k];
			assert(check3_retired(c, &result, &e) == -EIO);
			assert(pages[k].pa == saved_pa + 4096 && !observations);
			assert(!result.timeline && !result.seqno && !result.fence);
			assert(timeline.refs == 1 && rq.refs == 1 && obj.pins == 1);
			pages[k].pa = saved_pa;
			change_on_validate = change_on_observe = NULL;
		}
	}
	defer_until_valid = false;
	assert(check3_retired(c, &j, &e) == -ENODATA && observations == 1);
	puts("CHECK-3 rejected changes in observe and final valid on all 3 pages, no publication");
	assert(check3_collect(c) == -EIO && timeline.refs == 1);
	c->session.live = 0;
	c->session.last.stop.flags = N150_C3_STOP_OK;
	assert(check3_collect(c) == -EIO && timeline.refs == 1);
	d.drm.dev = true;
	c->cpu_revoked = true;
	assert(!check3_collect(c) && !check3_collect(c));
	assert(!timeline.refs && !rq.refs && !ctx.refs && !obj.pins && !obj.refs);
	drm_syncobj_put(&so);
	free(eb.fences);
	assert(!so.refs);
	printf("CHECK-3 host: %u admission refusals, one-shot, syncobj, retire retry, STOP refs passed\n",
	    rejected);
}
