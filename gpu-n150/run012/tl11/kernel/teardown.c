// SPDX-License-Identifier: MIT
/* Staged GT power, PTEs, TLB and uncore finalization with RAM-backed
 * register, timer and LinuxKPI boundaries. No console or GPU access. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define __illumos__ 1
#define IMMU_NPE_RETIRE 1
#define __iomem
#define GEN8_PAGE_PRESENT 1
#define I915_GTT_PAGE_SIZE 4096ULL
#define BIT(i) (1U << (i))
#define READ_ONCE(x) (x)
#define RB_EMPTY_ROOT(p) (!*(p))
#define list_empty(p) (!*(p))
#define llist_empty list_empty
#define atomic_read(p) (*(p))
#define IS_ALIGNED(x,a) (!((x) & ((a)-1)))
#define GEM_BUG_ON(x) assert(!(x))
#define I915_NUM_ENGINES 3
#define FW_DOMAIN_ID_COUNT 3
#define GEN12_OA_TLB_INV_CR 9
#define INTEL_SUBMISSION_ELSP 1
#define IS_ALDERLAKE_P(i) ((i)->adl)
#define i915_vm_to_ggtt(vm) ((vm)->gt->ggtt)
#define to_gt(i) ((i)->gt)
#define for_each_engine(e,g,j) for ((j)=0;(j)<I915_NUM_ENGINES;(j)++) if (((e)=(g)->engine[j]))
#define for_each_sgt_daddr(a,it,p) for ((it).i=0;(it).i<(p)->n && (((a)=(p)->addr[(it).i]),1);++(it).i)
typedef uint32_t u32;
typedef uint64_t u64, dma_addr_t, gen8_pte_t;
typedef unsigned int intel_engine_mask_t;
enum intel_engine_id { RCS0, BCS0, VCS0 };
struct sgt_iter { unsigned i; };
struct sg_table { u64 addr[4]; unsigned n; };
struct i915_vma_resource {
	u64 start, node_size, guard;
	struct { struct sg_table *pages; } bi;
};
struct i915n_lifetime {
	bool vm_initialized, closed, ptes_restored;
	unsigned pte_count, hwsp_mask;
	u64 *pte_shadow, teardown_epoch;
	struct { u64 private_epoch; bool stopping, cpu_revoked; } check3;
};
struct intel_uncore_forcewake_domain {
	unsigned id, mask, wake_count;
	struct intel_uncore *uncore;
	int timer;
};
struct intel_uncore {
	struct drm_i915_private *i915;
	struct intel_uncore_forcewake_domain *fw_domain[FW_DOMAIN_ID_COUNT];
	unsigned fw_domains, fw_domains_active, fw_domains_saved, fw_domains_timer;
	int lock, fw_get_funcs, user_forcewake_count, pmic_bus_access_nb;
	u64 *regs;
};
struct drm_i915_private {
	struct intel_gt *gt;
	struct i915n_lifetime i915n;
	struct intel_uncore uncore;
	int drm, adl;
};
struct i915_address_space {
	struct intel_gt *gt;
	struct drm_i915_private *i915;
	u64 total;
	int mutex;
	struct { int rb_root; } pending_unbind;
	struct { u64 encode; } *scratch[1];
	u64 (*pte_encode)(u64, unsigned, u32);
};
struct i915_ggtt {
	struct i915_address_space vm;
	int alias, userfault_list;
	u64 *gsm;
	void (*invalidate)(struct i915_ggtt *);
};
struct work { int work; };
struct wake { int count; struct work work; };
struct i915_vma { int obj; };
struct intel_engine_cs {
	unsigned mmio_base;
	struct { struct i915_vma *vma; } status_page;
	struct intel_gt *gt;
	struct drm_i915_private *i915;
	struct intel_uncore *uncore;
	enum intel_engine_id id;
	unsigned mask;
	struct { int request, done, mcr; union { int mcr_reg, reg; } reg; } tlb_inv;
	struct wake wakeref;
	struct { struct work work; int systole; } heartbeat;
	int barrier_tasks;
	struct { int timer, preempt; } execlists;
};
struct intel_gt {
	struct drm_i915_private *i915;
	struct i915_ggtt *ggtt;
	struct intel_uncore *uncore;
	struct intel_engine_cs *engine[I915_NUM_ENGINES];
	struct { unsigned engine_mask; } info;
	struct { int flags; } reset;
	int awake, user_wakeref, wedge, submission_method;
	struct wake wakeref;
	struct { int work, active, enabled, timer; } rps;
	struct { int enabled; } rc6;
	struct { struct work retire_work; } requests;
};
enum fault {
	GOOD, PCI_LOST, CPU_ACTIVE, NO_EPOCH, ALIAS, LOCKED, IN_FLIGHT, USERFAULT,
	CHANGED, FAILED_CLEAR, LOST_BETWEEN_CHECKS, EMPTY, DOMAIN, MISSING, EXTRA,
	WRONG_ID, WRONG_MASK, NO_DONE, NO_REQUEST, RESET, LATE_RESET, TIMEOUT,
	LOST_ENGINE, LOST_OWNER, UNPLUGGED,
	HWSP_MISSING, HWSP_LATE_RESET, HWSP_OWNER_LOST, HWSP_RING_LIVE,
	HWSP_BAD_MODE, HWSP_MASK_CHANGED, HWSP_NO_FW, LAST
};
static struct drm_i915_private gpu;
static struct intel_gt root;
static struct i915_ggtt gg;
static struct intel_engine_cs engines[3];
static struct intel_uncore_forcewake_domain domains[3];
static typeof(*gg.vm.scratch[0]) scratch;
static u64 memory[9], shadow[9], bar;
static struct i915_vma status[3];
static int masks, posted, ordinary, reclaimed;
static int scenario, owned, failed, writes, reads, requests, waits, held, shutdowns, unmaps;
static bool mutex_trylock(int *m) { if (*m) return false; *m = 1; return true; }
static void mutex_unlock(int *m) { assert(*m); *m = 0; }
#define spin_lock(m) assert(mutex_trylock(m))
#define spin_unlock mutex_unlock
#define intel_gt_mcr_lock(g,p) do { assert((g)==&root && !held); *(p)=1; held=1; } while (0)
#define intel_gt_mcr_unlock(g,f) do { assert((g)==&root && held && (f)); held=0; } while (0)
static int i915n_owner_status(struct drm_i915_private *i, int err)
{ assert(i == &gpu && !err); return !owned || failed ? -EIO : 0; }
static bool i915n_memory_closed(struct drm_i915_private *i)
{ return failed || !owned || i->i915n.closed; }
static void i915n_memory_fault(struct drm_i915_private *i) { assert(i == &gpu); failed++; }
static u64 gen8_get_pte(u64 *p)
{
	assert(p >= memory && p < memory+9 && !failed);
	reads++;
	if (scenario == LOST_BETWEEN_CHECKS && reads == 4) owned = 0;
	return *p;
}
static void gen8_set_pte(u64 *p, u64 value)
{
	assert(p > memory && p < memory+8 && owned && !failed);
	writes++;
	if (scenario != FAILED_CLEAR || value) *p = value;
}
static u64 encode(u64 a, unsigned pat, u32 flags) { assert(!pat && !flags); return a | 1; }
static void invalidate(struct i915_ggtt *g) { assert(g == &gg); }
static void intel_uncore_write_fw(struct intel_uncore *u, int reg, int value)
{
	assert(u == &gpu.uncore && held && u->lock && owned && !failed);
	assert(reg == (requests == 3 ? GEN12_OA_TLB_INV_CR : requests + 1));
	assert(value && !memory[1] && !memory[2] && !memory[3] && !memory[4]);
	requests++;
}
#define intel_gt_mcr_multicast_write_fw(g,r,x) intel_uncore_write_fw((g)->uncore,r,x)
static int wait_for_invalidate(struct intel_engine_cs *e)
{
	assert(!held && requests == 4 && !gpu.uncore.lock && e == engines + waits);
	if (++waits == 2) {
		if (scenario == LATE_RESET) root.reset.flags = 1;
		if (scenario == LOST_ENGINE) root.info.engine_mask ^= 4;
		if (scenario == LOST_OWNER) owned = 0;
		if (scenario == TIMEOUT) return -ETIMEDOUT;
	}
	return 0;
}
#define intel_gt_pm_is_awake(g) ((g)->awake)
#define intel_engine_pm_is_awake(e) ((e)->wakeref.count)
#define i915n_work_in_flight(p) (*(p))
#define intel_rps_is_active(p) ((p)->active)
#define intel_rps_is_enabled(p) ((p)->enabled)
#define check3_workers_idle(g) (!(g)->wedge)
#define cancel_delayed_work_sync(p) do { assert(!(p)->work); shutdowns++; } while (0)
#define timer_shutdown_sync(p) do { assert(*(p)); *(p)=0; shutdowns++; } while (0)
#define intel_rps_disable(p) do { assert(shutdowns == 11); (p)->enabled=0; } while (0)
#define intel_rc6_disable(p) do { assert(!root.rps.enabled); (p)->enabled=0; } while (0)
#define hrtimer_active(p) (*(p))
#define i915n_terminal(i) ((i)->i915n.teardown_epoch == 77 && (i)->i915n.ptes_restored)
#define lkpi_npe_unbinding(d,n) ((d)==&gpu.drm && (n)==77 && owned && !failed)
#define intel_uncore_has_forcewake(u) ((u)->fw_domains)
#define intel_uncore_needs_flr_on_fini(u) false
#define iosf_mbi_punit_acquire() assert(mutex_trylock(&held))
#define iosf_mbi_punit_release() mutex_unlock(&held)
#define iosf_mbi_unregister_pmic_bus_access_notifier_unlocked(p) assert(held && (p)==&gpu.uncore.pmic_bus_access_nb)
#define intel_uncore_fw_domains_fini(u) do { assert(held); (u)->fw_domains=0; } while (0)
static int lkpi_ggtt_iounmap(int *drm, u64 **slot)
{
	assert(drm == &gpu.drm && slot == &gpu.uncore.regs && *slot == &bar && !held);
	assert(!gpu.uncore.fw_domains && !unmaps++);
	*slot = NULL;
	return 0;
}
#define RING_HWSTAM 0x98
#define RING_MI_MODE 0x9c
#define MODE_IDLE BIT(9)
#define STOP_RING BIT(8)
#define HWS_NEEDS_PHYSICAL(i) false
#define fetch_and_zero(p) __extension__ ({ __typeof__(*(p)) tmp = *(p); *(p) = NULL; tmp; })
#define i915_vma_unpin(v) do { assert((v)==&status[0]); reclaimed++; } while (0)
#define i915_gem_object_unpin_map(o) assert((o)==1)
#define i915_gem_object_put(o) assert((o)==1)
static void intel_engine_set_hwsp_writemask(struct intel_engine_cs *e, u32 mask)
{
	assert(e == &engines[0] && mask == ~0u && !gpu.i915n.closed);
	ordinary++;
}
#define ENGINE_WRITE_FW(e,r,v) do { \
	assert((r)==RING_HWSTAM && (v)==~0u && (e)==&engines[masks] && \
	       gpu.i915n.closed && !gpu.i915n.ptes_restored && !writes && \
	       memory[2] == 0x10001 && held == 0 && !failed && owned && \
	       !root.reset.flags && gpu.uncore.fw_domains_active==7); \
	if (++masks == 2 && scenario == HWSP_OWNER_LOST) owned=0; \
} while (0)
#define ENGINE_READ_FW(e,r) read_mode((e),(r))
static __attribute__((unused)) u32 read_mode(struct intel_engine_cs *e, int reg)
{
	assert(reg == RING_MI_MODE && e == &engines[posted % 3] && owned && !failed);
	if (++posted == 2) {
		if (scenario == HWSP_LATE_RESET) root.reset.flags = 1;
		if (scenario == HWSP_RING_LIVE) return MODE_IDLE;
		if (scenario == HWSP_BAD_MODE) return ~0u;
		if (scenario == HWSP_MASK_CHANGED) root.info.engine_mask ^= 4;
		if (scenario == HWSP_NO_FW) gpu.uncore.fw_domains_active = 0;
	}
	return MODE_IDLE | STOP_RING;
}
#include "teardown.h"
static void setup(int f)
{
	scenario = GOOD;
	owned = 1;
	masks = posted = ordinary = reclaimed = 0;
	failed = writes = reads = requests = waits = held = shutdowns = unmaps = 0;
	memset(memory, 0, sizeof(memory));
	memset(shadow, 0, sizeof(shadow));
	memory[0] = 0x4001; memory[8] = 0x5001;
	gpu = (struct drm_i915_private){ .gt=&root, .adl=1,
		.i915n={ .vm_initialized=true, .check3={ .private_epoch=77 },
			.pte_count=9, .pte_shadow=shadow },
		.uncore={ .i915=&gpu, .fw_domains=7, .fw_domains_active=7,
			.fw_get_funcs=1, .regs=&bar } };
	scratch.encode = 0x40001;
	gg = (struct i915_ggtt){ .gsm=memory, .invalidate=invalidate,
		.vm={ .gt=&root, .i915=&gpu, .total=9*4096, .scratch={&scratch},
			.pte_encode=encode } };
	root = (struct intel_gt){ .i915=&gpu, .ggtt=&gg, .uncore=&gpu.uncore,
		.info={ .engine_mask=7 }, .submission_method=INTEL_SUBMISSION_ELSP,
		.rc6={.enabled=1}, .rps={.enabled=1,.timer=1} };
	for (unsigned i=0; i<3; ++i) {
		status[i].obj=1;
		gpu.uncore.fw_domain[i] = &domains[i];
		domains[i] = (struct intel_uncore_forcewake_domain){
			.id=i, .mask=BIT(i), .uncore=&gpu.uncore };
		root.engine[i] = &engines[i];
		engines[i] = (struct intel_engine_cs){ .status_page.vma=&status[i], .mmio_base=0x2000*(i+1), .id=i, .mask=BIT(i),
			.gt=&root, .i915=&gpu, .uncore=&gpu.uncore,
			.execlists={ .timer=1, .preempt=1 },
			.tlb_inv={ .request=1, .done=1, .mcr=i==1, .reg={i+1} } };
	}
	if (f != EMPTY) {
		struct sg_table table = { .n=2, .addr={0x10000,0x20000} };
		struct i915_vma_resource r = { .start=8192, .guard=4096,
			.node_size=8192, .bi.pages=&table };
		gen8_ggtt_insert_entries(&gg.vm, &r, 0, 0);
		assert(memory[1] == scratch.encode && memory[2] == 0x10001 &&
			memory[3] == 0x20001 && memory[4] == scratch.encode);
		assert(writes == 4 && !failed);
	}
	scenario = f;
	writes = reads = 0;
	gpu.i915n.closed = gpu.i915n.check3.stopping = gpu.i915n.check3.cpu_revoked = true;
	switch (f) {
	case PCI_LOST: owned = 0; break;
	case CPU_ACTIVE: gpu.i915n.check3.cpu_revoked = false; break;
	case NO_EPOCH: gpu.i915n.check3.private_epoch = 0; break;
	case ALIAS: gg.alias = 1; break;
	case LOCKED: gg.vm.mutex = 1; break;
	case IN_FLIGHT: gg.vm.pending_unbind.rb_root = 1; break;
	case USERFAULT: gg.userfault_list = 1; break;
	case CHANGED: memory[4] ^= 0x1000; break;
	case DOMAIN: gpu.uncore.fw_domains_active = 3; break;
	case MISSING: root.engine[2] = NULL; break;
	case EXTRA: root.info.engine_mask = 3; break;
	case WRONG_ID: engines[1].id = 0; break;
	case WRONG_MASK: engines[2].mask = 1; break;
	case NO_DONE: engines[1].tlb_inv.done = 0; break;
	case NO_REQUEST: engines[1].tlb_inv.request = 0; break;
	case RESET: root.reset.flags = 2; break;
	case HWSP_MISSING: engines[1].status_page.vma = NULL; break;
	case UNPLUGGED: gg.gsm = NULL; break;
	}
}
int main(void)
{
	setup(GOOD);
	gpu.i915n.teardown_epoch=77;
	gpu.i915n.ptes_restored=true;
	gpu.i915n.hwsp_mask=7;
	cleanup_status_page(&engines[0]);
	assert(!ordinary && !masks && reclaimed==1 && !engines[0].status_page.vma);
	setup(GOOD);
	gpu.i915n.teardown_epoch=77;
	gpu.i915n.ptes_restored=true;
	gpu.i915n.hwsp_mask=3;
	cleanup_status_page(&engines[0]);
	assert(!ordinary && !masks && !reclaimed && engines[0].status_page.vma && failed);
	setup(GOOD);
	gpu.i915n.closed=false;
	gpu.i915n.check3.private_epoch=0;
	cleanup_status_page(&engines[0]);
	assert(ordinary==1 && reclaimed==1 && !engines[0].status_page.vma);
	setup(GOOD);
	assert(!i915n_ggtt_restore(&gpu) && requests == 4 && waits == 3 && writes == 4);
	assert(!i915n_ggtt_restore(&gpu) && requests == 4 && waits == 3 && writes == 4);
	assert(masks==3 && posted==6 && gpu.i915n.hwsp_mask==7);
	gpu.i915n.hwsp_mask=3;
	assert(i915n_ggtt_restore(&gpu)==-EIO && masks==3 && writes==4);
	gpu.i915n.hwsp_mask=7;
	memory[4] = 0x3001;
	assert(i915n_ggtt_restore(&gpu) == -EIO && writes == 4);
	for (int f=1; f<LAST; ++f) {
		setup(f);
		assert(i915n_ggtt_restore(&gpu) == -EIO && !gpu.i915n.ptes_restored);
		assert(!held && !gpu.uncore.lock && gg.vm.mutex == (f == LOCKED));
		assert(memory[0] == 0x4001 && memory[8] == 0x5001 && !unmaps);
		if ((f <= EMPTY && f != FAILED_CLEAR) || f == RESET || f == UNPLUGGED) assert(!writes);
		if (f < LATE_RESET || f >= UNPLUGGED) assert(!requests);
		if (f >= HWSP_MISSING) assert(!writes && !gpu.i915n.hwsp_mask && masks <= 2);
		if (f == HWSP_MISSING || f == DOMAIN || f == EMPTY || f == CHANGED) assert(!masks);
	}
	setup(GOOD);
	gpu.i915n.closed = false;
	i915n_set_pte(&gg, memory, 0x6001);
	assert(failed && memory[0] == 0x4001 && !writes);
	i915n_set_pte(&gg, memory+6, 0x6001);
	assert(!memory[6] && !writes);
	setup(GOOD);
	gpu.i915n.closed = false;
	struct sg_table table = { .n=2, .addr={4096,8192} };
	struct i915_vma_resource r = { .start=8192, .guard=4096,
		.node_size=4096, .bi.pages=&table };
	gen8_ggtt_insert_entries(&gg.vm, &r, 0, 0);
	assert(failed && !writes);
	setup(GOOD);
	engines[1].heartbeat.systole = 1;
	assert(check3_park(&root) == -EBUSY && !shutdowns);
	engines[1].heartbeat.systole = 0;
	root.wakeref.work.work = 1;
	assert(check3_park(&root) == -EBUSY && !shutdowns);
	root.wakeref.work.work = 0;
	assert(!check3_park(&root) && !root.rps.enabled && !root.rc6.enabled);
	assert(!i915n_ggtt_restore(&gpu));
	assert(!check3_forcewake_idle(&gpu.uncore));
	gpu.uncore.fw_domains_active = 0;
	domains[2].timer = 1;
	assert(!check3_forcewake_idle(&gpu.uncore));
	domains[2].timer = 0;
	domains[1].wake_count = 1;
	assert(!check3_forcewake_idle(&gpu.uncore));
	domains[1].wake_count = 0;
	assert(check3_forcewake_idle(&gpu.uncore));
	assert(i915n_uncore_dispose(&gpu) && !unmaps);
	gpu.i915n.teardown_epoch = 77;
	assert(!i915n_uncore_dispose(&gpu) && unmaps == 1 && !gpu.uncore.regs);
	assert(i915n_uncore_dispose(&gpu) && unmaps == 1);
	puts("Status pages: masks before PTE rollback, no MMIO in terminal cleanup, foreign mask retained. RAM only.");
	printf("PTE rollback: %d refusals, preserved foreign PTEs, full TLB mask, retry without writes, timer/forcewake and uncore release. RAM only.\n", LAST-1);
}
