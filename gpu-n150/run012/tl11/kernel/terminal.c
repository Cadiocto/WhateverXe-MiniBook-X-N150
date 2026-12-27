// SPDX-License-Identifier: MIT
/* Invoke the real final VMA release with controlled fence, page and PCI
 * boundaries. The test deliberately provides no MMIO or PTE backend. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
struct pci_dev { int ticket; };
struct drm_i915_private {
	struct { struct pci_dev *dev; } drm;
	struct intel_gt *gt;
	bool terminal;
};
struct i915_address_space {
	struct drm_i915_private *i915;
	struct intel_gt *gt;
	int resv_ref;
	bool is_dpt, ggtt, ready;
	struct { int rb_root; } pending_unbind;
};
struct i915_ggtt { struct i915_address_space vm; };
struct intel_gt { struct i915_ggtt *ggtt; };
struct dma_fence { int status; };
struct ops { void (*unbind_vma)(void); };
struct i915_vma_resource {
	struct i915_address_space *vm;
	struct ops *ops;
	struct { int pending; } chain;
	int hold_count;
	bool wakeref, needs_wakeref, skip_pte_rewrite, allocated;
	struct dma_fence unbind_fence;
};
struct i915_vma {
	struct i915_address_space *vm;
	struct i915_vma_resource *resource;
	struct ops *ops;
	int flags, node, obj;
	bool fence, userfault, iomap, write, active, pinned;
};
#define to_pci_dev(d) (d)
#define to_gt(i) ((i)->gt)
#define i915n_terminal(i) ((i)->terminal)
#define i915_is_ggtt(v) ((v)->ggtt)
#define i915n_gen8_retire_ready(v) ((v)->ready)
#define kref_read(p) (*(p))
#define refcount_read kref_read
#define atomic_read kref_read
#define RB_EMPTY_ROOT(p) (!*(p))
#define i915_vma_has_userfault(v) ((v)->userfault)
#define i915_vma_has_ggtt_write(v) ((v)->write)
#define i915_vma_is_active(v) ((v)->active)
#define i915_vma_is_pinned(v) ((v)->pinned)
#define dma_fence_get_status(f) ((f)->status)
#define dma_fence_test_signaled_flag dma_fence_get_status
#define I915_VMA_BIND_MASK 3
#define I915_VMA_ERROR 4
#define I915_VMA_CAN_FENCE 8
#define atomic_and(v,p) (*(p) &= (v))
enum mode { GGTT, PPGTT, NO_STOP, NO_RESV, ALIAS, WRONG_OP, DPT, STILL_PINNED,
	ACTIVE, FENCE, CPU, MAP, POSTED_WRITE, HELD, CHAINED, ALREADY, WAKE, PENDING,
	BAD_ROOT, NO_ALLOCATION, DENIED, LOST, DEBT, NO_FENCE, UNSIGNALED,
	STATUS, STALE, END };
static struct pci_dev pci;
static struct drm_i915_private gpu;
static struct i915_vma vma;
static int scenario, events;
static void ppgtt_unbind_vma(void) { assert(0); }
static void intel_ggtt_unbind_vma(void) { assert(0); }
static int lkpi_pci_unbind_enter(struct pci_dev *d)
{
	assert(d == &pci && !pci.ticket && !events);
	if (scenario == DENIED) return -EIO;
	if (scenario == LOST) gpu.terminal = false;
	d->ticket++;
	return 0;
}
static void lkpi_pci_io_exit(struct pci_dev *d)
{ assert(d == &pci && d->ticket == 1); d->ticket--; }
static int i915n_flush_tlb_debt(int obj)
{ assert(pci.ticket && obj == 3); return scenario == DEBT ? -EIO : 0; }
static struct dma_fence *i915_vma_resource_unbind(struct i915_vma_resource *r, void *debt)
{
	assert(!debt && pci.ticket && !events++ && vma.resource == r);
	assert(!r->needs_wakeref && r->skip_pte_rewrite);
	if (scenario == NO_FENCE) return NULL;
	if (scenario == STALE) gpu.terminal = false;
	r->unbind_fence.status = scenario == STATUS ? -EIO : scenario != UNSIGNALED;
	return &r->unbind_fence;
}
static void dma_fence_put(struct dma_fence *f)
{ assert(pci.ticket && events++ == 1 && f == &vma.resource->unbind_fence && f->status == 1); }
static void i915_vma_detach(struct i915_vma *v)
{ assert(pci.ticket && events++ == 2 && v == &vma && !v->flags && !v->resource); }
static void vma_unbind_pages(struct i915_vma *v)
{ assert(pci.ticket && events++ == 3 && v == &vma && v->node); }
static void drm_mm_remove_node(int *node)
{ assert(pci.ticket && events++ == 4 && node == &vma.node && *node); *node = 0; }
#include "terminal.h"
int main(void)
{
	for (int f=GGTT; f<END; ++f) {
		struct i915_ggtt gg;
		struct intel_gt gt = { &gg };
		struct i915_address_space vm = { .gt=&gt, .i915=&gpu, .resv_ref=1,
			.ready=f != BAD_ROOT, .is_dpt=f == DPT };
		struct ops ops = { f == GGTT || f == ALIAS || f == WRONG_OP ?
			intel_ggtt_unbind_vma : ppgtt_unbind_vma };
		gg.vm = vm;
		gg.vm.ggtt = true;
		vm.ggtt = f == ALIAS;
		vm.pending_unbind.rb_root = f == PENDING;
		vm.resv_ref = f != NO_RESV;
		gpu = (struct drm_i915_private){ .drm.dev=&pci, .gt=&gt, .terminal=f != NO_STOP };
		struct i915_vma_resource res = { .vm=f == GGTT ? &gg.vm : &vm, .ops=&ops,
			.hold_count=1+(f == HELD), .chain.pending=1+(f == CHAINED),
			.allocated=f != NO_ALLOCATION, .wakeref=f == WAKE,
			.needs_wakeref=true, .unbind_fence.status=f == ALREADY };
		vma = (struct i915_vma){ .flags=15, .node=1, .obj=3, .vm=res.vm,
			.resource=&res, .ops=&ops, .pinned=f == STILL_PINNED,
			.active=f == ACTIVE, .fence=f == FENCE, .userfault=f == CPU,
			.iomap=f == MAP, .write=f == POSTED_WRITE };
		events = 0;
		scenario = f;
		int ret = i915n_unbind_final(&vma);
		assert(!pci.ticket);
		if (f < NO_STOP)
			assert(!ret && events == 5 && !vma.resource && !vma.node);
		else
			assert(ret == -EIO && events == (f >= NO_FENCE) &&
				vma.node == 1 && vma.resource == &res && vma.flags == 15);
	}
	printf("VMA final release: GGTT and PPGTT, %d refusals, retained on fence or epoch failure. RAM only.\n", END-2);
}
