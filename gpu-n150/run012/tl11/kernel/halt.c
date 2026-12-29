/* SPDX-License-Identifier: MIT
 * Exercise the production stop sequence. Register values and external
 * kernel services are controlled observations, never hardware evidence. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t u32;
typedef int intel_wakeref_t;
#define I915_MAX_GT 2
#define I915_NUM_ENGINES 4
#define I915N_SUBMIT_STOP (1U << 30)
#define BIT(i) (1U << (i))
#define RCS0 0
#define I915N_GT_NONE 0
#define I915N_GT_READY 3
#define I915N_LIVE 4
#define RING_MI_MODE 0
#define RING_HEAD 1
#define RING_TAIL 2
#define MODE_IDLE 0x200
#define STOP_RING 0x100
#define HEAD_WRAP_COUNT 0xffe00000U
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define HEAD_ADDR 0x1ffffc
#define TAIL_ADDR 0x1ffff8
#define FORCEWAKE_ALL 255
#define GUC_STATUS 0xc000
#define GS_MIA_IN_RESET 1
#define GS_MIA_MASK (7u << 16)
#define READ_ONCE(v) (v)
#define WRITE_ONCE(v,x) ((v) = (x))
#define atomic_read(p) (*(p))
#define atomic_read_acquire(p) (*(p))
#define to_pci_dev(p) (p)
#define GRAPHICS_VER(i) ((i)->gen)
#define IS_ALDERLAKE_P(i) ((i)->adl)
#define intel_uc_uses_guc(u) ((u)->active)
#define intel_uc_uses_huc(u) ((u)->huc)
#define intel_gt_is_wedged(g) ((g)->wedged)
#define i915_reset_count(e) (*(e))
#define MAX_ENGINE_CLASS 5
#define i915_reset_engine_count(e, engine) ((engine)->resets)
#define i915_sched_engine_is_empty(p) (!*(p))
#define ENGINE_READ_FW(e,r) read_register(e,r)
struct drm_i915_private;
struct intel_gt;
struct guc_ct_buffer_desc { u32 head, tail, status; };
struct intel_guc_ct_buffer {
	int lock;
	struct guc_ct_buffer_desc *desc;
	u32 head, tail, size, resv_space, space;
	bool broken;
};
struct intel_uc_fw { bool running; };
struct intel_engine_cs {
	unsigned id, class, mmio_base, resets;
	struct intel_gt *gt;
	struct drm_i915_private *i915;
	int *uncore, *sched_engine, retire;
	u32 reg[3];
};
struct intel_gt {
	struct drm_i915_private *i915;
	struct { unsigned id; u32 engine_mask; } info;
	struct { unsigned flags; } reset;
	int *uncore;
	bool wedged;
	struct {
		bool active, huc, submission, rc;
		struct intel_guc {
			struct intel_uc_fw fw;
			int tlb_pending, stalled_request;
			struct { bool enabled; void (*disable)(struct intel_guc *); } interrupts;
			struct intel_guc_ct { bool enabled, opening; unsigned rpm_epoch;
				struct { struct intel_guc_ct_buffer send, recv; } ctbs;
				struct { int dispatching, lock, pending, incoming; } requests;
			} ct;
			int outstanding_submission_g2h;
		} guc;
	} uc;
	struct intel_engine_cs *engine[I915_NUM_ENGINES];
};
struct i915n_lifetime {
	u32 submission_gate, phase, gt[I915_MAX_GT];
	bool closed, mmio_ready, irq_ready;
	int irq_error, requests[I915_MAX_GT][I915_NUM_ENGINES];
};
struct drm_i915_private {
	struct { void *dev; } drm;
	struct i915n_lifetime i915n;
	struct intel_gt *gt[I915_MAX_GT];
	unsigned gen, gpu_error;
	int runtime_pm, irq_gate;
	bool adl, irqs_enabled;
};
struct i915n_check3 {
	struct drm_i915_private *i915;
	bool stopping, cpu_revoked, halted, aux_stopped;
	u32 halt_mask, halt_seq;
	/* Expected closed epoch and queue positions, never dereference these. */
	const struct guc_ct_buffer_desc *halt_tx, *halt_rx;
	u32 halt_epoch, halt_tail, halt_head, halt_tx_size, halt_rx_size, halt_resv;
	uint64_t halt_generation;
	struct i915n_stopped_engine {
		int *scheduler;
		struct intel_engine_cs *engine;
		u32 base, class_id, resets, head;
	} stopped[8 * sizeof(u32)];
	struct { bool live; struct { struct { unsigned generation; } grant; } last; } session;
};
static struct drm_i915_private gpu;
static struct intel_gt gt;
static struct intel_engine_cs rings[3], twin;
static struct i915n_check3 trial;
static struct guc_ct_buffer_desc tx_desc, rx_desc;
static int scenario, owned, pending, core, fault, rpm, forced, writes, reads;
static bool lkpi_pci_busmaster_owned(void *d) { assert(d == &gpu); return owned; }
static bool lkpi_pci_io_closed(void *d) { assert(d == &gpu); return fault; }
static int i915n_owner_status(struct drm_i915_private *d, int rc)
{ assert(d == &gpu); return fault || !owned ? -EIO : rc; }
static int intel_runtime_pm_get_if_in_use(int *p)
{ assert(!rpm && p == &gpu.runtime_pm); return rpm = scenario != 10; }
static void intel_runtime_pm_put(int *p,int w)
{
	assert(p == &gpu.runtime_pm && rpm && w && !forced);
	rpm = 0;
	switch (scenario) {
	case 64: ++gpu.gpu_error; break;
	case 77: gpu.irq_gate = 1; break;
	case 78: gpu.i915n.irq_error = -EIO; break;
	case 79: gpu.i915n.irq_ready = false; break;
	case 80: gpu.i915n.submission_gate++; break;
	case 81: owned = 1; break;
	case 82: twin = rings[2]; gt.engine[2] = &twin; break;
	case 83: gpu.i915n.requests[0][1] = 1; break;
	case 84: ++rings[1].class; break;
	case 85: ++rings[0].mmio_base; break;
	case 86: ++trial.session.last.grant.generation; break;
	}
}
static void intel_uncore_forcewake_get(int *u, unsigned m)
{ assert(u == &core && m == FORCEWAKE_ALL && rpm && !forced); forced = 1; }
static void intel_uncore_forcewake_put(int *u, unsigned m)
{ assert(u == &core && m == FORCEWAKE_ALL && rpm && forced); forced = 0; if (scenario == 63 || scenario == 81) owned = 0; }
static int i915n_irq_stop(struct drm_i915_private *d)
{
	assert(d == &gpu && rpm && !forced);
	if (scenario == 11) return -EIO;
	d->irq_gate = scenario == 12;
	return 0;
}
static void i915n_memory_fault(struct drm_i915_private *d)
{ assert(d == &gpu && !forced && !rpm); fault = 1; }
static u32 intel_uncore_read_fw(int *u, int r)
{
	assert(u == &core && r == GUC_STATUS && rpm && forced);
	if (scenario == 13) return ~0U;
	if (scenario == 14) return 0;
	if (scenario == 15) return 1 | (1 << 16);
	if (scenario == 16 && writes == 3) return 0;
	if (scenario == 46) return 0;
	return GS_MIA_IN_RESET;
}
static u32 read_register(struct intel_engine_cs *e, unsigned r)
{
	assert(forced && rpm && r < 3 && e->id < 3);
	++reads;
	if (scenario == 17 && reads == 10) return ~0U;
	if (scenario == 18 && reads == 11) return 0x18;
	if (scenario == 19 && reads == 18) return 0x40;
	if (scenario == 87 && reads == 18) rings[1].reg[1] = rings[1].reg[2] = 24;
	if (scenario == 88 && reads == 27) ++rx_desc.tail;
	return e->reg[r];
}
static int intel_engine_stop_cs(struct intel_engine_cs *e)
{
	assert(rpm && forced && e->id == (unsigned)writes && writes < 3);
	++writes;
	e->reg[0] = MODE_IDLE | STOP_RING;
	if (scenario == 20 && writes == 2) return -ETIMEDOUT;
	if (scenario == 21 && writes == 1) e->reg[0] &= ~STOP_RING;
	if (scenario == 22 && writes == 2) e->reg[0] &= ~MODE_IDLE;
	if (scenario == 23 && writes == 2) owned = 0;
	if (scenario == 24 && writes == 3) ++gpu.gpu_error;
	if (scenario == 25 && writes == 1) gt.info.engine_mask ^= 4;
	if (scenario == 62 && writes == 3) ++rings[1].resets;
	if (scenario == 26 && writes == 2) gt.reset.flags = 1;
	if (scenario == 27 && writes == 2) return 1;
	if (scenario == 89 && writes == 3) rings[0].reg[1] = rings[0].reg[2] = 40;
	return 0;
}
#define intel_uc_uses_guc_submission(u) ((u)->submission)
#define intel_uc_uses_guc_rc(u) ((u)->rc)
static int resets, commits, disabled, sanitized, fw_changes, lock_depth;
static bool check3_workers_idle(struct intel_gt *g)
{ return g == &gt && scenario != 37 && !(scenario == 38 && commits); }
static bool intel_guc_is_fw_running(struct intel_guc *g)
{ assert(g == &gt.uc.guc); return g->fw.running; }
static void check_lock(int *p, bool acquire)
{
	struct intel_guc_ct *ct = &gt.uc.guc.ct;
	int *locks[] = { &ct->ctbs.send.lock, &ct->ctbs.recv.lock, &ct->requests.lock };
	if (!acquire) --lock_depth;
	assert(lock_depth >= 0 && lock_depth < 3 && locks[lock_depth] == p);
	if (acquire) ++lock_depth;
}
#define spin_lock(p) check_lock(p, true)
#define spin_unlock(p) check_lock(p, false)
#define spin_lock_irqsave(p,f) do { (f) = 1; spin_lock(p); } while (0)
#define spin_unlock_irqrestore(p,f) do { assert(f); spin_unlock(p); } while (0)
#define list_empty(p) (!*(p))
#define ct_to_guc(ct) (&gt.uc.guc)
#define INTEL_UC_FIRMWARE_LOADABLE 1
#define intel_uc_fw_is_loaded(fw) ((fw)->running)
static void intel_uc_fw_change_status(struct intel_uc_fw *fw, int status)
{
	assert(fw == &gt.uc.guc.fw && status == INTEL_UC_FIRMWARE_LOADABLE);
	assert(resets == 1 && !fw_changes && !lock_depth);
	fw_changes++;
	if (scenario != 54) fw->running = false;
}
#define intel_guc_ct_rpm_check actual_ct_check
#include "ct.h"
#undef intel_guc_ct_rpm_check
static __attribute__((noinline)) int intel_guc_ct_rpm_check(struct intel_guc_ct *ct, bool commit)
{
	assert(forced && rpm && commit && !commits && ct == &gt.uc.guc.ct);
	commits++;
	if (scenario == 40) ++rx_desc.tail;
	int ret = actual_ct_check(ct, commit);
	if (scenario == 41) --ct->rpm_epoch;
	return ret;
}
static void intel_guc_disable_interrupts(struct intel_guc *g)
{
	assert(forced && !disabled && commits == 1 && g == &gt.uc.guc);
	disabled++;
	if (scenario != 42) g->interrupts.enabled = false;
	if (scenario == 52) ++rx_desc.tail;
	if (scenario == 55) ++tx_desc.head;
	if (scenario == 56) g->ct.ctbs.recv.space--;
	if (scenario == 57) g->ct.enabled = false;
}
static int intel_reset_guc(struct intel_gt *g)
{
	assert(g == &gt && disabled == 1 && !resets && !writes);
	resets++;
	if (scenario == 43) return -ETIMEDOUT;
	if (scenario == 44) owned = 0;
	if (scenario == 53) ++rx_desc.tail;
	if (scenario == 58) ++rx_desc.status;
	if (scenario == 59) ++tx_desc.tail;
	if (scenario == 60) ++g->uc.guc.ct.requests.incoming;
	if (scenario == 61) ++g->uc.guc.ct.rpm_epoch;
	return 0;
}
static void intel_guc_ct_sanitize(struct intel_guc_ct *ct)
{
	assert(ct == &gt.uc.guc.ct && resets == 1 && !sanitized);
	sanitized++;
	if (scenario != 45) ct->enabled = false;
}
static bool check3_parked(struct intel_gt *g) { assert(g == &gt); return scenario != 65; }
static int check3_park(struct intel_gt *g) { return check3_parked(g) ? 0 : -EBUSY; }
static void intel_uncore_forcewake_flush(int *u, unsigned m)
{ assert(u == &core && m == FORCEWAKE_ALL && rpm && !forced && owned); }
static bool check3_forcewake_idle(int *u)
{ assert(u == &core && !rpm && !forced); return scenario != 66; }
static int i915n_ggtt_restore(struct drm_i915_private *d)
{
	assert(d == &gpu && forced && rpm && writes == 3);
	switch (scenario) {
	case 67: return -EIO;
	case 69: rings[0].reg[0] &= ~STOP_RING; break;
	case 70: rings[1].reg[0] &= ~MODE_IDLE; break;
	case 71: rings[2].reg[1] = rings[2].reg[2] = 16; break;
	case 72: rings[0].reg[1] += 1 << 21; break;
	case 73: ++rx_desc.tail; break;
	case 74: gt.uc.guc.fw.running = true; break;
	case 75: twin = rings[1]; gt.engine[1] = &twin; break;
	case 76: gpu.irq_gate = 1; break;
	}
	return 0;
}
#include "quiesce.h"
static void setup(int n)
{
	scenario = n;
	assert(!lock_depth);
	resets = commits = disabled = sanitized = fw_changes = 0;
	writes = reads = fault = pending = rpm = forced = 0;
	owned = 1;
	memset(&gpu, 0, sizeof(gpu));
	memset(&gt, 0, sizeof(gt));
	gpu.drm.dev = &gpu;
	gpu.gt[0] = &gt;
	gpu.gen = 12;
	gpu.adl = true;
	gpu.i915n = (struct i915n_lifetime){
	    .submission_gate = I915N_SUBMIT_STOP, .phase = I915N_LIVE,
	    .gt = { I915N_GT_READY }, .closed = true,
	    .mmio_ready = true, .irq_ready = true };
	gt.i915 = &gpu;
	gt.info.engine_mask = 7;
	gt.uncore = &core;
	for (unsigned i = 0; i < 3; ++i) {
		gt.engine[i] = &rings[i];
		rings[i] = (struct intel_engine_cs){
		    .id=i, .mmio_base=0x2000*(i+1), .gt=&gt, .i915=&gpu,
		    .uncore=&core, .sched_engine=&pending, .reg={0,8,8} };
	}
	trial = (struct i915n_check3){ .i915=&gpu, .stopping=true, .cpu_revoked=true };
	trial.session.live = true;
	trial.session.last.grant.generation = 1;
	if (n >= 37) {
		struct intel_guc_ct *ct = &gt.uc.guc.ct;
		tx_desc = (struct guc_ct_buffer_desc){ .head = 3, .tail = 3 };
		rx_desc = (struct guc_ct_buffer_desc){ .head = 5, .tail = 5 };
		ct->ctbs.send = (struct intel_guc_ct_buffer){
		    .desc = &tx_desc, .size = 32, .tail = 3 };
		ct->ctbs.recv = (struct intel_guc_ct_buffer){
		    .desc = &rx_desc, .size = 64, .head = 5, .resv_space = 4, .space = 59 };
		gt.uc.guc.fw.running = n != 39;
		gt.uc.active = gt.uc.guc.ct.enabled = gt.uc.guc.interrupts.enabled = true;
		gt.uc.guc.interrupts.disable = intel_guc_disable_interrupts;
	}
	switch (n) {
	case 68: rings[2].class = MAX_ENGINE_CLASS; break;
	case 47: gt.uc.submission = true; break;
	case 48: gt.uc.rc = true; break;
	case 49: gt.uc.guc.tlb_pending = 1; break;
	case 50: gt.uc.guc.stalled_request = 1; break;
	case 1: owned = 0; break;
	case 2: trial.cpu_revoked = false; break;
	case 3: gpu.i915n.submission_gate++; break;
	case 4: gt.uc.active = true; break;
	case 5: gt.uc.huc = true; break;
	case 6: gt.wedged = true; break;
	case 7: gpu.gt[1] = &gt; break;
	case 8: gt.info.engine_mask = 6; break;
	case 9: gt.engine[2] = NULL; break;
	case 28: gt.uc.guc.ct.enabled = true; break;
	case 29: gt.uc.guc.ct.requests.dispatching = 1; break;
	case 30: pending = 1; break;
	case 31: rings[2].id = 1; break;
	case 32: gpu.i915n.requests[0][2] = 1; break;
	case 33: gt.uc.guc.outstanding_submission_g2h = 1; break;
	case 34: trial.session.last.grant.generation = 0; break;
	case 35: gpu.i915n.irq_ready = false; break;
	case 36: gt.uc.guc.ct.opening = true; break;
	}
}
int main(void)
{
	setup(0);
	assert(!check3_halt(&trial) && trial.halted && writes == 3 && reads == 27);
	assert(!check3_halt(&trial) && writes == 3 && reads == 54);
	rings[1].reg[0] = 0;
	assert(check3_halt(&trial) == -EIO && fault && writes == 3);
	assert(!rpm && !forced);
	for (int n = 1; n <= 89; ++n) {
		if (n == 51) continue;
		setup(n);
		int rc = check3_halt(&trial);
		assert(rc < 0 && !trial.halted && !rpm && !forced);
		if (n > 68) assert(fault && writes == 3);
		if (n <= 12 || (n >= 13 && n <= 15) || (n > 27 && n < 62) || n == 65 || n == 68)
			assert(!writes);
		if (n == 20) assert(rc == -ETIMEDOUT && writes == 2);
		if (n == 23) assert(writes == 2 && reads == 3);
		if (n == 1 || n == 10) assert(rc == -EBUSY);
		if (n == 52 || (n >= 55 && n <= 57))
			assert(disabled && !resets && !fw_changes && !sanitized);
		if (n == 53 || n == 54 || (n >= 58 && n <= 61))
			assert(resets && fw_changes && sanitized && !trial.aux_stopped);
		if (n == 54) assert(gt.uc.guc.fw.running);
	}
	for (int n = 0; n < 6; n++) {
		setup(51);
		assert(!check3_halt(&trial) && trial.halted && writes == 3);
		switch (n) {
		case 0: ++gpu.gpu_error; break;
		case 1: ++rings[2].resets; break;
		case 2: ++trial.session.last.grant.generation; break;
		case 3: rings[2].reg[1] = rings[2].reg[2] = 64; break;
		case 4: gt.info.engine_mask = 3; gt.engine[2] = NULL; break;
		case 5: twin = rings[0]; gt.engine[0] = &twin; break;
		}
		assert(check3_halt(&trial) == -EIO && fault && writes == 3);
		assert(!rpm && !forced && commits == 1 && resets == 1 && !lock_depth);
	}
	setup(51);
	assert(!check3_halt(&trial) && trial.halted && trial.aux_stopped);
	assert(!check3_halt(&trial) && writes == 3 && reads == 54 && !fault);
	assert(commits == 1 && disabled == 1 && resets == 1 && sanitized == 1);
	assert(fw_changes == 1 && !gt.uc.guc.fw.running);
	++rx_desc.tail;
	assert(check3_halt(&trial) == -EIO && fault && writes == 3 && reads == 54);
	assert(commits == 1 && resets == 1 && fw_changes == 1 && !lock_depth);
	assert(!rpm && !forced);
	puts("Auxiliary GuC: late G2H before reset, after reset and on retry rejected, stale RUNNING rejected. RAM only.");
	puts("Headless GT: 3 streamers, three observations including after GGTT restore, 88 refusals and 6 changed retries, no extra STOP, wake references balanced. RAM only.");
	return 0;
}
