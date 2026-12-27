// SPDX-License-Identifier: MIT
/* Invoke the actual session hooks against a 3-page store and counted I/O. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t u32;
typedef unsigned long pgoff_t;
struct device { int seen; };
struct drm_device { struct device *dev; };
struct drm_i915_private { struct drm_device drm; };
struct sg_table { u32 *sgl; unsigned int nents; };
struct drm_i915_gem_object {
	struct { void *resv; unsigned long size; struct drm_device *dev; } base;
	struct { struct sg_table *pages; } mm;
};
struct i915n_check3 {
	struct drm_i915_gem_object *obj;
	struct drm_i915_private *i915;
	struct { struct { u32 id[4]; } last; } session;
};
struct n150_c3_binding { int val; };
struct n150_c3_job { int val; };
struct n150_c3_engine { int val; };
#define DMA_RESV_USAGE_READ 2
#define DMA_BIDIRECTIONAL 0
#define IS_ERR_OR_NULL(p) (!(p))
#define ARRAY_SIZE(x) (sizeof(x)/sizeof(*(x)))

static struct device dev;
static struct drm_i915_private gpu = { { &dev } };
static u32 mem[3072];
static struct sg_table st = { mem, 3 };
static struct drm_i915_gem_object bo = { { &st, 12288, &gpu.drm }, { &st } };
static struct i915n_check3 client = { &bo, &gpu, { { { 1, 2, 3, 0xfeed } } } };
static int stop, busy, fail, inflight, locked, closed, reads, for_cpu, for_device;
static int check3_current(void *p) { return p == &client && !closed; }
static int check3_bind(void *p, u32 h, struct n150_c3_binding *b)
{ (void)p; (void)b; return h ? 0 : -ENOENT; }
static int check3_retired(void *p, struct n150_c3_job *j, struct n150_c3_engine *e)
{ (void)p; (void)e; return j ? 0 : -EAGAIN; }
static int i915n_submission_enter(void *p)
{ assert(p == &gpu && !inflight); return ++inflight; }
static void i915n_submission_exit(void *p)
{ assert(p == &gpu && inflight && !locked); inflight--; }
static int i915n_memory_closed(void *p) { assert(p == &gpu); return closed; }
static int i915_gem_object_trylock(void *p, void *ww)
{ assert(p == &bo && !ww && !locked); return busy ? 0 : ++locked; }
static void i915_gem_object_unlock(void *p) { assert(p == &bo && locked); locked--; }
static int i915_gem_object_has_struct_page(void *p) { return p == &bo; }
static int i915_gem_object_has_pinned_pages(void *p) { return p == &bo && locked; }
static bool dma_resv_test_signaled(void *p, int usage)
{
	assert(p == &st && usage == 2 && locked);
	return fail != 2;
}
static unsigned backing_checks;
static bool i915n_check3_backing(struct i915n_check3 *c, bool bind)
{
	assert(c==&client && !bind && locked && inflight);
	++backing_checks;
	return !closed && (fail<7 || fail>9 || backing_checks!=(unsigned)(fail-6));
}
#define sg_page(p) (p)
static u32 *i915_gem_object_get_page(struct drm_i915_gem_object *o, unsigned i)
{
	assert(o==&bo && i<3 && locked && inflight);
	return fail==(int)i+10 ? NULL : &mem[i];
}
static void mb(void)
{
	assert(locked && inflight);
	if (!for_cpu) {
		assert(!reads && backing_checks==2);
		++for_cpu;
		closed=fail==3;
	} else {
		assert(!for_device && !closed);
		++for_device;
		closed=fail==4;
	}
}
static int i915_gem_object_read_from_page(void *p, unsigned off, void *b, size_t n)
{
	assert(p == &bo && locked && inflight && !closed && for_cpu == 1);
	assert(off == reads * n && n == 128 && off + n <= sizeof(mem));
	assert(off / 4096 == (off + n - 1) / 4096);
	++reads;
	if (fail == 5) return -EAGAIN;
	memcpy(b, (char *)mem + off, n);
	if (stop == reads) closed = 1;
	return 0;
}
static bool check3_readback_valid(struct i915n_check3 *c, bool complete)
{
	assert(c == &client && reads == 96 && for_device && !locked);
	return !complete || fail != 6;
}
#include "words.h"

static int run(bool done)
{
	struct n150_c3_job j = {0};
	int err;
	reads = closed = for_cpu = for_device = backing_checks = 0;
	err = done ? check3_retired_checked(&client, &j, NULL) :
		     check3_bind_checked(&client, 1, NULL);
	assert(!inflight && !locked);
	return err;
}

int main(void)
{
	assert(check3_retired_checked(&client, NULL, NULL) == -EAGAIN);
	assert(check3_bind_checked(&client, 0, NULL) == -ENOENT && !for_cpu);
	for (unsigned i = 0; i < 3072; ++i)
		mem[i] = client.session.last.id[i % 4] ^ 0xc93f7801u ^ (i * 0x3c6ef35fu);
	for (int done = 0; done <= 1; ++done) {
		if (done) mem[1535] ^= 0x9e3779b9u;
		assert(run(done) == 0 && reads == 96 && for_device == 1);
		assert(run(!done) == -EIO && reads == 96 && for_device == 1);
		for (unsigned i = 0; i < 3072; ++i) {
			mem[i] ^= 1;
			assert(run(done) == -EIO && reads == 96 && for_device == 1);
			mem[i] ^= 1;
		}
	}
	for (stop = 1; stop <= 96; ++stop)
		assert(run(true) == -EIO && reads == stop && !for_device);
	stop = 0;
	busy = 1;
	assert(run(true) == -EBUSY && !for_cpu);
	busy = 0;
	bo.base.resv = NULL;
	assert(run(true) == -EBUSY && !for_cpu);
	bo.base.resv = &st;
	fail = 2;
	assert(run(true) == -EBUSY && !for_cpu);
	fail = 3;
	assert(run(true) == -EIO && !reads && !for_device);
	fail = 4;
	assert(run(true) == -EIO && for_device == 1);
	fail = 5;
	assert(run(true) == -EIO && reads == 1 && for_device == 1);
	fail = 6;
	assert(run(true) == -EIO && reads == 96 && for_device == 1);
	for (fail=7; fail<=12; ++fail) {
		assert(run(true)==-EIO);
		if (fail==9) assert(reads==96 && for_device==1);
		else assert(!reads && !for_cpu && !for_device);
	}
	fail = 0;
	st.nents = 2;
	assert(run(true)==-EIO && !for_cpu);
	st.nents = 4;
	assert(run(true) == -EIO && !for_cpu);
	puts("GEM host readback: 2 clean, 6144 corrupt words rejected, 96 STOP positions, busy, pending, missing reservation, 3 lease losses, 3 wrong kmap pages, fence and read errors passed");
}
