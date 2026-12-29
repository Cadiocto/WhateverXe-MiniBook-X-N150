// SPDX-License-Identifier: MIT
/* Real remove, CHECK-3 close, LKPI handler/vector teardown and SRCU cutoff.
 * Real NPE cutoff, quiesce and UNBIND. Synthetic DDI, PCI state, locks, GPU halt and private DRM. No device access. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "check3_session.h"
#define __illumos__ 1
#define IMMU_NPE_RETIRE 1
#define LKPI_NPE_RETIRE 1
typedef uint64_t u64;
typedef unsigned int uint_t;
typedef int kmutex_t, kcondvar_t, kthread_t, ddi_taskq_t;
typedef void *ddi_intr_handle_t;
typedef void (*irq_handler_t)(void);
struct work_struct { int running; };
struct pci_dev {
	int irq;
	void (*release)(void);
	bool msi_enabled, msix_enabled;
	struct lkpi_pci_irq *lkpi_irq;
	struct drm_device *data;
};
#include "vector.h"
struct drm_file { int tag; };
struct drm_device {
	struct pci_dev *dev;
	bool registered, unplugged;
	void *primary, *render;
};
struct i915n_check3 {
	int lock;
	u64 private_epoch;
	bool halted, stopping, cpu_revoked;
	void *owner, *ctx, *obj, *rq, *timeline;
	struct drm_file *file;
	struct drm_file *bound_file;
	const void *grant_vm, *grant_client;
	void *bound_ctx, *bound_owner, *source, *view, *pages, *reservation;
	void *pinned[16], *objects[16];
	void *backing[16], *reservations[16];
	struct { uint64_t address; unsigned handle; } fine, workaround;
	unsigned count;
	struct drm_i915_private *i915;
	struct n150_check3_session session;
};
struct i915n_lifetime {
	int phase, submission_gate, gt[1], tlb_failed, irq_error, stop_error;
	bool closed, gem_registered, mmio_ready, irq_ready;
	int hw, scratch[1], pte_count, private_objects;
	bool ptes_restored, fences_ready, vm_initialized, display_ready, pm_enabled;
	void *pte_shadow;
	u64 teardown_epoch;
	int (*revoke_mappings)(struct drm_device *);
	struct i915n_check3 check3;
};
struct i915_ggtt { struct { int scratch[1], resv_ref; } vm; };
struct intel_gt {
	struct i915_ggtt *ggtt;
	struct { int flags; } reset;
	int closed_vma, uncore, uc;
	struct { int active_list; } timelines;
};
struct drm_i915_private {
	struct drm_device drm;
	int wq, unordered_wq, display;
	struct { struct { int list; } contexts; } gem;
	struct i915n_lifetime i915n;
	bool do_release, irqs_enabled;
	int irq_gate, irq_transition;
};
enum { I915N_GT_NONE, I915N_OPREGION, I915N_HW_NONE, I915N_SUBMIT_STOP = 0x40000000, I915N_LIVE = 7, I915N_GT_READY = 8 };
enum failure {
	MSI, INTX, BLOCK, CPU_BUSY, NO_HALT, STALE_IDLE, STALE_DRAIN,
	BAD_OWNER, OPEN, QUARANTINE, TLB, IRQ_RUNNING, IRQ_ENABLED, IRQ_ERROR,
	NO_VECTOR, WRONG_IRQ, EXTRA_VECTOR, MSIX, BAD_DEV_ID, BUSY_LOCK,
	BAD_PHASE, NO_MAPPING, NO_GT, MINOR, NO_HANDLER, LOST, WRONG_GEN, WRONG_THREAD,
	WRONG_STATE, STILL_MASTER, MAPS_OPEN, SUBMIT_OPEN, COMMAND, PCI_READ,
	IO_BUSY, IDLE_CHANGED, DRAIN_CHANGED, STALE_UNBIND, DENY_HANDLER,
	DISABLE, REMOVE, FAULT_DISABLE, FAULT_REMOVE, LOST_AFTER_HANDLER,
	CHANGED_MSI, DENY_VECTOR, HELD_VECTOR, FREE, FAULT_FREE, LOST_AFTER_FREE,
	LOST_UNPLUG, USERS_BUSY, LATE_WORK, WAKE, TIMER, PTE_STALE, ACTIVE_UC, RESET,
	REAP, CONTEXT, TIMELINE, GT_FAIL, AFTER_GT, RETAINED, EXTRA_BO, GSM_FAIL, LOST_GSM,
	SCRATCH, EXTRA_RESV, STILL_HELD, LATE, REGIONS, LOST_MMIO, UNCORE, LOST_UNCORE, LAST
};
static struct drm_i915_private gpu;
static struct pci_dev pci;
static struct lkpi_irq_vec vec, *vector[2];
static struct lkpi_pci_irq pool;
static ddi_intr_handle_t handle;
static int thread;
static int fault, stopped, reports, status, tickets, errors, checks;
static int disabled, removed, cancelled, freed, reclaimed, unplugged, srcu;
static bool mutex_trylock(int *lock)
{
	if (*lock) return false;
	*lock = 1;
	return true;
}
static void mutex_lock(int *p) { assert(mutex_trylock(p)); }
static void mutex_unlock(int *p) { assert(*p == 1); *p = 0; }
#define mutex_enter mutex_lock
#define mutex_exit mutex_unlock
#define mutex_owned(p) (*(p))
#define MUTEX_HELD(p) (*(p))
static void mutex_destroy(int *p) { assert(!*p); }
#define cv_destroy mutex_destroy
#define cv_wait(a,b) assert(0)
#define cv_broadcast(p) ((void)(p))
#define ddi_taskq_destroy(tq) assert(0)
#define curthread (&thread)
#define servicing_interrupt() false
#define ASSERT assert
#define WARN(...) ((void)0)
#define cmn_err(...) ((void)0)
#define dev_warn(...) ((void)0)
#define DDI_SUCCESS 0
#define READ_ONCE(p) (p)
#define WRITE_ONCE(p,v) ((p) = (v))
#define atomic_fetch_or(mask,ptr) ((void)(*(ptr) |= (mask)))
#define atomic_read_acquire(p) (*(p))
#define atomic_read(p) (*(p))
#define atomic_set(p,v) (*(p)=(v))
#define to_pci_dev(d) (d)
#define pci_get_drvdata(d) ((d)->data)
#define pci_set_drvdata(d,val) ((d)->data = (val))
#define pdev_to_i915(d) ((struct drm_i915_private *)(d)->data)
#define i915n_retain(...) 0
#define drm_dev_is_unplugged(d) ((d)->unplugged)
#define i915_request_put(rq) assert(0)
#define intel_timeline_put(tl) assert(0)
#define i915_gem_object_put(obj) assert(0)
#define i915_gem_object_unpin_pages(obj) assert(0)
#define i915_gem_context_put(ctx) assert(0)
static int revoke(struct drm_device *d)
{
	assert(d == &gpu.drm && !stopped);
	return fault == CPU_BUSY ? -EBUSY : 0;
}
static bool check3_quiet(struct i915n_check3 *c)
{
	return c->stopping && c->cpu_revoked;
}
static int check3_halt(struct i915n_check3 *c)
{
	assert(!c->lock && c->stopping && c->cpu_revoked && !stopped);
	c->halted = fault != NO_HALT;
	return 0;
}
/* The DDI and PCI boundary is in memory. The four functions in
 * owner.h come unchanged from the staged LinuxKPI. */
enum { LKPI_ACTIVE = 1, LKPI_GEM, LKPI_MASTER_CLAIMED, LKPI_MASTER_UNCLAIMED,
       LKPI_IO_STOP = 8, LKPI_IO_UNBIND = 16, PCI_COMMAND_MEMORY = 2 };
struct lkpi_npe_stage {
	struct lkpi_pdev *lp;
	struct drm_device *drm;
	u64 gen;
	unsigned int state, submit_gate;
	bool removing;
};
struct lkpi_pdev {
	struct lkpi_npe_stage *lp_stage;
	kthread_t *lp_busy_thread, *lp_cmd_thread;
	int lp_cmd_lock, lp_master_state, lp_expected_command;
	bool lp_removed, lp_probe_active, lp_maps_closed;
	u64 lp_idle_done, lp_drain_done;
};
static struct lkpi_pdev lp;
static struct lkpi_npe_stage stage;
static void lkpi_pci_dev_release(void) { assert(0); }
static struct lkpi_pdev *lkpi_pdev(struct pci_dev *d) { assert(d == &pci); return &lp; }
static bool lkpi_npe_bound(struct lkpi_npe_stage *s, struct lkpi_pdev *p)
{
	assert(p == &lp && s == &stage);
	return !(stopped && fault == BAD_OWNER) &&
		!(removed && fault == LOST_AFTER_HANDLER) &&
		!(freed && fault == LOST_AFTER_FREE) &&
		!(unplugged && fault == LOST_UNPLUG);
}
static int lkpi_io_read(struct lkpi_pdev *p)
{
	assert(p == &lp && p->lp_cmd_lock);
	return LKPI_IO_STOP | LKPI_IO_UNBIND | tickets | (fault == IO_BUSY);
}
static int lkpi_command_read_locked(struct pci_dev *d, uint16_t *value)
{
	assert(d == &pci && lp.lp_cmd_lock && !tickets && !gpu.i915n.check3.lock);
	*value = PCI_COMMAND_MEMORY | (fault == COMMAND ? 4 : 0);
	checks++;
	return fault == PCI_READ ? -EIO : 0;
}
static u64 lkpi_pci_unbind_generation(struct pci_dev *d)
{ assert(d == &pci); return 70 + (fault == STALE_UNBIND); }
static int lkpi_pci_stop_begin(struct pci_dev *d)
{
	assert(d == &pci && !stopped && stage.submit_gate == 2 && gpu.i915n.closed);
	stopped++;
	lp.lp_idle_done = 70 + (fault == STALE_IDLE);
	lp.lp_drain_done = 70 + (fault == STALE_DRAIN);
	return 0;
}
static int lkpi_pci_busmaster_release(struct pci_dev *d, bool quiesced)
{
	assert(d == &pci && stopped && quiesced && lp.lp_idle_done == 70 && lp.lp_drain_done == 70);
	lp.lp_master_state = fault == STILL_MASTER ? LKPI_MASTER_CLAIMED : LKPI_MASTER_UNCLAIMED;
	lp.lp_maps_closed = fault != MAPS_OPEN;
	lp.lp_expected_command = PCI_COMMAND_MEMORY;
	switch (fault) {
	case WRONG_GEN: stage.gen++; break;
	case WRONG_THREAD: lp.lp_cmd_thread = NULL; break;
	case WRONG_STATE: stage.state = 0; break;
	case SUBMIT_OPEN: stage.submit_gate = 0; break;
	case IDLE_CHANGED: lp.lp_idle_done++; break;
	case DRAIN_CHANGED: lp.lp_drain_done++; break;
	}
	return 0;
}
static bool lkpi_pci_io_closed(struct pci_dev *p)
{ assert(p == &pci); return stopped && fault != OPEN; }
static bool lkpi_pci_unbind_ok(struct pci_dev *p)
{ assert(p == &pci); return !errors; }
static bool lkpi_pci_busmaster_quarantined(struct pci_dev *p)
{ assert(p == &pci); return fault == QUARANTINE; }
static bool lkpi_pci_busmaster_owned(struct pci_dev *p)
{ assert(p == &pci); return !stopped; }
static void lkpi_npe_remove_result(struct drm_device *d, int err)
{
	assert(d == &gpu.drm && !tickets && err <= 0);
	reports++;
	status = err;
}
static int lkpi_pci_unbind_enter(struct pci_dev *p)
{
	assert(p == &pci && !tickets && stopped && !errors && checks >= 2);
	if ((!cancelled && fault == DENY_HANDLER) || (cancelled && fault == DENY_VECTOR))
		return -EIO;
	tickets++;
	return 0;
}
static void lkpi_pci_io_exit(struct pci_dev *p)
{ assert(p == &pci && tickets == 1); tickets--; }
static void lkpi_pci_memory_fault(struct pci_dev *p)
{ assert(p == &pci); errors++; }
static int ddi_intr_disable(ddi_intr_handle_t h)
{
	assert(tickets == 1 && h == &vec && !disabled && !removed && !vec.lv_lock);
	disabled++;
	if (fault == FAULT_DISABLE) errors++;
	return fault == DISABLE;
}
static int ddi_intr_block_disable(ddi_intr_handle_t *h, int n)
{ assert(fault == BLOCK && n == 1); return ddi_intr_disable(*h); }
static int ddi_intr_remove_handler(ddi_intr_handle_t h)
{
	assert(tickets == 1 && h == &vec && disabled && !removed && !errors);
	removed++;
	if (fault == FAULT_REMOVE) errors++;
	if (fault == CHANGED_MSI) pci.msi_enabled = false;
	return fault == REMOVE;
}
static void cancel_work_sync(struct work_struct *w)
{ assert(w == &vec.lv_work && !cancelled); cancelled++; }
static int ddi_intr_free(ddi_intr_handle_t h)
{
	assert(tickets == 1 && h == &vec && removed && cancelled && !freed && !errors);
	assert(!gpu.i915n.irq_ready && !vec.lv_requested && !vec.lv_dev_id && !lkpi_irq_table[0]);
	freed++;
	if (fault == FAULT_FREE) errors++;
	return fault == FREE;
}
static void kmem_free(void *p, size_t size)
{
	assert(freed && !errors && p && size && !vec.lv_users);
	reclaimed++;
}
static int lkpi_npe_cutoff(struct drm_device *, u64);
static int lkpi_drm_unplug_srcu;
static void synchronize_srcu(int *p)
{ assert(p == &lkpi_drm_unplug_srcu && gpu.drm.unplugged && reclaimed == 4); srcu++; }
static int drm_dev_illumos_unplug(struct drm_device *d)
{ assert(d == &gpu.drm && !tickets && srcu == 1 && !gpu.irq_transition); unplugged++; return fault == USERS_BUSY ? -EBUSY : 0; }
#include "owner.h"
#include "release.h"
/* Exercise the actual finalizer and epoch checks. No DDI or hardware
 * runs here. Lower GT, memory-manager, MMIO and firmware services are
 * controlled boundaries. */
static struct intel_gt gt;
static struct i915_ggtt ggtt;
static int disposed;
#define smp_load_acquire(p) (*(p))
static struct intel_gt *to_gt(struct drm_i915_private *i) { assert(i == &gpu); return &gt; }
#define list_empty(p) (!*(p))
#define kref_read(p) (*(p))
#define intel_uc_uses_guc(p) (*(p))
#define flush_workqueue(q) assert(q)
#define rcu_barrier() ((void)0)
static bool check3_workers_idle(struct intel_gt *g) { return g == &gt && fault != LATE_WORK; }
static bool check3_parked(struct intel_gt *g) { return g == &gt && fault != WAKE; }
static bool check3_forcewake_idle(int u) { return u == 1 && fault != TIMER; }
static int i915n_reap(struct drm_i915_private *d, u64 gen)
{
	assert(d == &gpu && gen == 70 && !disposed && !d->i915n.teardown_epoch);
	assert(!tickets && !errors && !pci.lkpi_irq && unplugged && srcu && freed);
	d->i915n.teardown_epoch = gen;
	disposed++;
	return fault == REAP ? -EIO : 0;
}
static int i915n_gt_dispose(struct intel_gt *g)
{
	assert(g == &gt && disposed++ == 1);
	gpu.i915n.gt[0] = I915N_GT_NONE;
	gpu.i915n.private_objects = fault == EXTRA_BO ? 2 : 1;
	if (fault == AFTER_GT) lp.lp_drain_done++;
	return fault == GT_FAIL ? -EIO : 0;
}
static void i915_gem_drain_workqueue(struct drm_i915_private *i)
{ assert(i == &gpu && disposed == 2); }
static bool i915n_ggtt_drain_freed(struct drm_i915_private *i)
{ assert(i == &gpu); return fault != RETAINED; }
static int i915n_ggtt_close_maps(struct drm_i915_private *i)
{
	assert(i == &gpu && disposed++ == 2 && !gpu.i915n.gt[0]);
	assert(gpu.i915n.private_objects == 1);
	if (fault == LOST_GSM) lp.lp_idle_done++;
	return fault == GSM_FAIL ? -EIO : 0;
}
static void i915_ggtt_driver_release(struct drm_i915_private *i)
{
	assert(i == &gpu && disposed++ == 3);
	ggtt.vm.scratch[0] = fault == SCRATCH;
	gpu.i915n.private_objects = fault == STILL_HELD;
	ggtt.vm.resv_ref = fault == EXTRA_RESV ? 2 : 1;
}
static void i915_ggtt_driver_late_release(struct drm_i915_private *i)
{ assert(i == &gpu && !gpu.i915n.private_objects && disposed++ == 4); gpu.i915n.vm_initialized = fault == LATE; }
static void intel_memory_regions_driver_release(struct drm_i915_private *i)
{ assert(i == &gpu && disposed++ == 5); if (fault == REGIONS) errors++; }
static void intel_opregion_cleanup(int x) { assert(x == 1 && disposed++ == 6); }
static void i915_perf_fini(struct drm_i915_private *i) { assert(i == &gpu && disposed++ == 7); }
static void i915_driver_mmio_release(struct drm_i915_private *i)
{ assert(i == &gpu && disposed++ == 8); if (fault == LOST_MMIO) stage.gen++; }
static int i915n_uncore_dispose(struct drm_i915_private *i)
{
	assert(i == &gpu && disposed++ == 9 && pci.data == &gpu.drm);
	if (fault == LOST_UNCORE) lp.lp_idle_done++;
	return fault == UNCORE ? -EIO : 0;
}
static void kvfree(void *p) { assert(p == &gt && disposed++ == 10); }
/* This teardown fixture has no bound reader. Receipt delivery is exercised
 * in iommu/chain.sh with the joined LinuxKPI implementation. */
static int lkpi_npe_snapshot_v1(struct drm_device *dev,
    const struct n150_check3_frame *m, int primary, int cleanup, int stop)
{
	(void)primary; (void)cleanup; (void)stop;
	assert(dev == &gpu.drm && m == &gpu.i915n.check3.session.last);
	assert(gpu.i915n.check3.lock);
	return -EPERM;
}
#include "path.h"
static void handler(void) { assert(0); }
static void setup(int f)
{
	struct i915n_lifetime *life = &gpu.i915n;
	struct i915n_check3 *c = &life->check3;
	fault = f;
	stopped = reports = status = tickets = errors = checks = 0;
	disabled = removed = cancelled = freed = reclaimed = unplugged = srcu = 0;
	lkpi_irq_hilevel = 1;
	lkpi_irq_nstuck = 0;
	gpu = (struct drm_i915_private){ .drm = { .dev = &pci, .registered = true } };
	pci = (struct pci_dev){ .irq = 1, .release = lkpi_pci_dev_release, .msi_enabled = f != INTX, .lkpi_irq = &pool, .data = &gpu.drm };
	*life = (struct i915n_lifetime){ .phase = I915N_LIVE, .gt = {I915N_GT_READY},
		.gem_registered = true, .revoke_mappings = revoke, .irq_ready = true, .mmio_ready = true };
	lp = (struct lkpi_pdev){ .lp_stage = &stage, .lp_busy_thread = curthread,
		.lp_cmd_thread = curthread, .lp_master_state = LKPI_MASTER_CLAIMED };
	stage = (struct lkpi_npe_stage){ .lp = &lp, .drm = &gpu.drm, .gen = 70,
		.state = f == INTX ? LKPI_ACTIVE : LKPI_GEM, .removing = true };
	disposed = 0;
	ggtt = (struct i915_ggtt){ .vm = { .scratch = { 1 }, .resv_ref = 2 } };
	gt = (struct intel_gt){ .ggtt = &ggtt, .uncore = 1, .uc = f == ACTIVE_UC };
	gt.reset.flags = f == RESET;
	gt.timelines.active_list = f == TIMELINE;
	gpu.gem.contexts.list = f == CONTEXT;
	gpu.wq = gpu.unordered_wq = gpu.display = 1;
	life->hw = I915N_OPREGION;
	life->ptes_restored = f != PTE_STALE;
	life->pte_shadow = &gt;
	life->fences_ready = life->vm_initialized = life->display_ready = true;
	c->private_epoch = 70;
	c->i915 = &gpu;
	c->owner = c;
	c->session.last.grant.generation = 70;
	c->session.live = c->session.spent = 1;
	lkpi_irq_table[0] = vector[0] = vector[1] = &vec;
	handle = &vec;
	pool = (struct lkpi_pci_irq){ .li_count = 1, .li_alloc = 1, .li_h = &handle,
		.li_vec = vector, .li_implicit = f == INTX };
	vec = (struct lkpi_irq_vec){ .lv_pdev = &pci, .lv_h = &vec, .lv_irq = 1,
		.lv_requested = true, .lv_hw_enabled = true, .lv_dev_id = &gpu,
		.lv_name = "i915", .lv_handler = handler, .lv_block = f == BLOCK };
	switch (f) {
	case TLB: life->tlb_failed = 1; break;
	case IRQ_RUNNING: gpu.irq_gate = 2; break;
	case IRQ_ENABLED: gpu.irqs_enabled = true; break;
	case IRQ_ERROR: life->irq_error = -ETIMEDOUT; break;
	case NO_VECTOR: pci.lkpi_irq = NULL; break;
	case WRONG_IRQ: pci.irq = 2; break;
	case EXTRA_VECTOR: pool.li_count = 2; break;
	case MSIX: pci.msix_enabled = true; break;
	case BAD_DEV_ID: vec.lv_dev_id = c; break;
	case BUSY_LOCK: gpu.irq_transition = 1; break;
	case BAD_PHASE: life->phase--; break;
	case NO_MAPPING: life->mmio_ready = false; break;
	case NO_GT: life->gt[0] = 0; break;
	case MINOR: gpu.drm.primary = &gpu; break;
	case NO_HANDLER: vec.lv_requested = false; break;
	case LOST: pool.li_lost = true; break;
	case HELD_VECTOR: vec.lv_users = 1; break;
	}
}
int main(void)
{
	for (int f = MSI; f < LAST; ++f) {
		setup(f);
		i915_pci_remove(&pci);
		assert(reports == 1 && pci.data == (f <= BLOCK ? NULL : &gpu.drm) && gpu.i915n.closed && !gpu.do_release);
		assert(!tickets && !lkpi_irq_lock && !lp.lp_cmd_lock && !gpu.i915n.check3.lock);
		assert(!gpu.irq_transition || f == BUSY_LOCK);
		assert(gpu.i915n.stop_error == status && gpu.drm.registered);
		if (f <= BLOCK) {
			assert(!status && disposed == 11 && !errors && !gpu.i915n.irq_ready);
			assert(!i915n_terminal(&gpu));
			assert(!pci.irq && !pci.lkpi_irq && !pci.msi_enabled && !pci.msix_enabled);
			assert(unplugged && srcu && !lkpi_irq_nstuck);
		} else {
			assert(status == (f == CPU_BUSY ? -EBUSY : -EIO));
			if (f == USERS_BUSY) {
				assert(!disposed && srcu && unplugged && errors && gpu.i915n.pte_shadow);
				assert(!gpu.i915n.teardown_epoch && !i915n_terminal(&gpu));
			}
			if (f >= LATE_WORK) {
				assert(unplugged && disposed < 11 && gpu.i915n.pte_shadow);
				assert(errors && !i915n_terminal(&gpu));
				if (f <= RESET) assert(!disposed);
			}
			assert(!unplugged || f >= LOST_UNPLUG);
			if (f >= WRONG_GEN && f <= STALE_UNBIND) assert(errors);
			if (f <= DENY_HANDLER) assert(!disabled && !removed && !freed);
			if (f >= DENY_HANDLER && f < FREE) assert(!freed);
			if (f >= DISABLE) assert(disabled == 1 && cancelled == 1);
			if (f >= REMOVE && f != FAULT_DISABLE) assert(removed == 1);
			if (f >= FREE) assert(freed == 1);
			if (f == DISABLE || f == REMOVE || f == FAULT_DISABLE || f == FAULT_REMOVE)
				assert(vec.lv_stuck && lkpi_irq_nstuck && !vec.lv_handler);
			if (f >= DENY_HANDLER && f <= FAULT_FREE)
				assert(errors && pci.lkpi_irq == &pool && !reclaimed);
			if (f >= LOST_AFTER_HANDLER) assert(!gpu.i915n.irq_ready);
			if (f == FAULT_DISABLE || f == DISABLE) assert(!removed);
			if (f == FAULT_FREE) assert(!pool.li_h[0] && pool.li_lost);
		}
		if (f == CPU_BUSY) {
			fault = MSI;
			i915_pci_remove(&pci);
			assert(reports == 2 && !status && disposed == 11 && gpu.i915n.stop_error == -EBUSY);
		}
		int seen = disabled + removed + freed + cancelled + unplugged + disposed;
		struct drm_device *saved = pci.data;
		i915_pci_remove(&pci);
		assert(pci.data == saved && seen == disabled + removed + freed + cancelled + unplugged + disposed);
		assert(stopped == 1 && !tickets);
	}
	printf("Private remove: MSI, INTx, block MSI, %d refusals, retry before STOP, no repeated DDI release, GT/GGTT/scratch/MMIO order, detach only after success. RAM only.\n", LAST - 3);
}
