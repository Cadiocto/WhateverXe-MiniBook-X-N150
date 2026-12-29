/* SPDX-License-Identifier: MIT
 * Compiled in i915_driver.c only in the paired Gate profile. */
#include "gem/i915_gem_context.h"
#include "gem/i915_gem_object.h"
#include <drm/drm_syncobj.h>

/* Bind once, under the exclusive PCI reservation, before drm_dev_register. */
int i915n_check3_reserve(struct drm_i915_private *i915,
			const struct i915n_check3_owner *o)
{
	struct pci_dev *d = to_pci_dev(i915->drm.dev);
	struct i915n_check3 *c = &i915->i915n.check3;

	if (!c->private_epoch || !o || !o->begin || !o->valid || !o->arm || !o->verify ||
	    !o->observe || d->vendor != 0x8086 ||
	    d->device != 0x46d4 || d->subsystem_vendor != 0x1e50 ||
	    d->subsystem_device != 0x8039 || d->revision || !d->bus ||
	    pci_dev_id(d) != 0x10 || i915->i915n.phase != I915N_ACTIVE ||
	    i915->i915n.gem_registered || !lkpi_pci_busmaster_owned(d) ||
	    i915n_memory_closed(i915) || c->owner)
		return -EPERM;
	c->i915 = i915;
	c->owner = o;
	return 0;
}

#include "i915n_binding.inc"

static bool check3_current(struct i915n_check3 *c)
{
	return c->owner && c->file && c->ctx && c->i915->i915n.phase == I915N_LIVE &&
	       !i915n_memory_closed(c->i915) &&
	       i915n_check3_origin(c) &&
	       c->owner->valid(c->file, &c->session.last.grant) &&
	       i915n_check3_origin(c);
}

static int check3_begin(void *arg, const u32 *id, u32 ctx_id,
			struct n150_c3_grant *g)
{
	struct i915n_check3 *c = arg;
	struct i915_gem_context *ctx;
	int err;

	void *client = READ_ONCE(c->file->driver_priv);
	const void *vm;

	if (IS_ERR_OR_NULL(client))
		return -EPERM;
	ctx = i915_gem_context_lookup(client, ctx_id);
	if (IS_ERR(ctx))
		return PTR_ERR(ctx);
	vm = READ_ONCE(ctx->vm);
	if (!vm || READ_ONCE(ctx->file_priv) != client ||
	    READ_ONCE(c->file->driver_priv) != client ||
	    !i915_gem_context_has_full_ppgtt(ctx) ||
	    i915_gem_context_is_closed(ctx)) {
		i915_gem_context_put(ctx);
		return -EPERM;
	}
	err = c->owner->begin(c->file, ctx, id, g);
	if (err) {
		i915_gem_context_put(ctx);
		return err;
	}
	c->ctx = ctx;
	c->grant_vm = vm;
	c->grant_client = client;
	/* Make dispatch close a stale grant without accepting the binding.
	 * Preserve the original value for the independent STOP identity check. */
	if (g->generation != c->private_epoch || !i915n_check3_origin(c))
		g->flags = 0;
	return 0;
}

static int check3_bind(void *arg, u32 handle, struct n150_c3_binding *b)
{
	struct i915n_check3 *c = arg;
	struct drm_i915_gem_object *obj;
	int err;

	if (!check3_current(c))
		return -EIO;
	obj = i915_gem_object_lookup(c->file, handle);
	if (!obj)
		return -ENOENT;
	if (obj->base.dev != &c->i915->drm || obj->base.size != 12288 ||
	    !i915_gem_object_is_shmem(obj) || i915_gem_object_is_userptr(obj)) {
		i915_gem_object_put(obj);
		return -EINVAL;
	}
	err = i915_gem_object_pin_pages_unlocked(obj);
	if (err) {
		i915_gem_object_put(obj);
		return err;
	}
	c->obj = obj; /* pinned even on a partial arm, until a verified STOP */
	if (!check3_current(c) || !i915n_check3_backing(c, true))
		return -EIO;
	err = c->owner->arm(obj, b);
	if (err)
		return err < 0 ? err : -EIO;
	return check3_current(c) && i915n_check3_backing(c, false) ? 0 : -EIO;
}

static int check3_job(void *arg, u32 handle, struct n150_c3_job *j)
{
	struct i915n_check3 *c = arg;
	struct drm_syncobj *s;
	struct dma_fence *f;
	bool same;

	if (!c->rq || !check3_current(c))
		return -EIO;
	s = drm_syncobj_find(c->file, handle);
	if (!s)
		return -ENOENT;
	f = drm_syncobj_fence_get(s);
	same = c->emitted && f == &c->rq->fence &&
	       c->fence_ctx == f->context && c->fence_seq == f->seqno &&
	       i915n_check3_backing(c, false);
	dma_fence_put(f);
	drm_syncobj_put(s);
	if (!same)
		return -EINVAL;
	j->timeline = c->rq->fence.context;
	j->seqno = c->rq->fence.seqno;
	j->fence = c->fence_id;
	return 0;
}

/* The last DMA read may finish after a reset or ownership loss. */
static bool check3_readback_valid(struct i915n_check3 *c, bool complete)
{
	struct i915_request *rq = c->rq;
	struct i915_gpu_error *error = &c->i915->gpu_error;

	if (!i915n_check3_backing(c, false))
		return false;
	if (!complete)
		return !rq && !c->emitted;
	return rq && c->emitted && rq->i915 == c->i915 &&
	       rq->engine && rq->engine->gt && rq->engine->gt == c->i915->gt[0] &&
	       rq->engine == rq->engine->gt->engine[RCS0] &&
	       c->fence_ctx == rq->fence.context && c->fence_seq == rq->fence.seqno &&
	       !READ_ONCE(rq->fence.error) && !READ_ONCE(rq->engine->gt->reset.flags) &&
	       c->reset == i915_reset_count(error) &&
	       c->engine_reset == i915_reset_engine_count(error, rq->engine) &&
	       atomic_read_acquire(&rq->i915n_hw_retired) &&
	       dma_fence_get_status(&rq->fence) == 1;
}

static int check3_retired(void *arg, struct n150_c3_job *j,
			  struct n150_c3_engine *e)
{
	struct i915n_check3 *c = arg;
	struct i915_request *rq = c->rq;
	struct i915_gpu_error *error = &c->i915->gpu_error;
	int err;

	if (!rq || !check3_current(c) ||
	    c->reset != i915_reset_count(error) ||
	    c->engine_reset != i915_reset_engine_count(error, rq->engine) ||
	    READ_ONCE(rq->engine->gt->reset.flags) || READ_ONCE(rq->fence.error))
		return -EIO;
	/* GLsync may signal before the retirement callback has unpinned. */
	if (!atomic_read_acquire(&rq->i915n_hw_retired))
		return -EAGAIN;
	if (dma_fence_get_status(&rq->fence) != 1)
		return -EIO;
	if (!c->emitted || c->fence_ctx != rq->fence.context ||
	    c->fence_seq != rq->fence.seqno || !i915n_check3_backing(c, false))
		return -EIO;
	err = c->owner->observe(rq, c->obj, e);
	if (err)
		return err;
	/* The observer may have waited for completion. Re-sample after
	 * the last owner callback, before publishing any job identity. */
	if (!check3_current(c) || c->rq != rq || !check3_readback_valid(c, true))
		return -EIO;
	j->timeline = rq->fence.context;
	j->seqno = rq->fence.seqno;
	j->fence = c->fence_id;
	return 0;
}

/*
 * Reserved headless CHECK-3 only. A successful return is a local veto
 * removed, never an IMMU receipt. Do not reset the device or touch the
 * display. A busy GuC, a powered-down GT or a lost owner cannot be
 * treated as an idle command streamer.
 */
#ifndef I915N_DISPLAY
#include "gt/intel_engine.h"
#include "gt/intel_engine_regs.h"
#include "gt/intel_engine_pm.h"
#include "gt/uc/intel_guc_reg.h"

static bool check3_stop_guard(struct i915n_check3 *c, struct intel_gt *gt)
{
	struct drm_i915_private *i915 = c->i915;
	struct i915n_lifetime *life = &i915->i915n;

	return READ_ONCE(i915->gt[0]) == gt && !READ_ONCE(gt->reset.flags) &&
	       !intel_gt_is_wedged(gt) && !i915n_owner_status(i915, 0) &&
	       !lkpi_pci_io_closed(to_pci_dev(i915->drm.dev)) &&
	       !atomic_read_acquire(&i915->irq_gate) && !READ_ONCE(i915->irqs_enabled) &&
	       READ_ONCE(life->irq_ready) && !READ_ONCE(life->irq_error) &&
	       READ_ONCE(life->closed) && READ_ONCE(life->mmio_ready) &&
	       atomic_read_acquire(&life->submission_gate) == I915N_SUBMIT_STOP &&
	       READ_ONCE(c->session.live) &&
	       READ_ONCE(c->session.last.grant.generation) == c->halt_generation &&
	       READ_ONCE(gt->info.engine_mask) == c->halt_mask &&
	       i915_reset_count(&i915->gpu_error) == c->halt_seq;
}

static bool check3_ring_stopped(struct intel_engine_cs *engine,
				struct i915n_stopped_engine *saved, bool first)
{
	u32 mode, head, tail;

	mode = ENGINE_READ_FW(engine, RING_MI_MODE);
	head = ENGINE_READ_FW(engine, RING_HEAD);
	tail = ENGINE_READ_FW(engine, RING_TAIL);
	if (mode == ~0U || head == ~0U || tail == ~0U ||
	    (mode & (MODE_IDLE | STOP_RING)) != (MODE_IDLE | STOP_RING) ||
	    (head & HEAD_ADDR) != (tail & TAIL_ADDR))
		return false;
	/* Equal pointers at a new position are evidence of progress. */
	head &= HEAD_ADDR | HEAD_WRAP_COUNT;
	if (first)
		saved->head = head;
	return saved->head == head;
}

static bool check3_mia_reset(struct intel_gt *gt)
{
	u32 status = intel_uncore_read_fw(gt->uncore, GUC_STATUS);

	return status != ~0U && (status & GS_MIA_IN_RESET) &&
	       !(status & GS_MIA_MASK);
}

/* Capture the expected transition before rpm_check commits. An odd
 * epoch alone is ambiguous after reopen. A drained queue may also
 * have progressed to a new pair of equal pointers. Compare the same
 * transport under the rpm_check lock order through STOP and retries.
 */
static bool check3_ct_idle_closed(struct i915n_check3 *c, struct intel_guc_ct *ct,
				  bool capture)
{
	struct intel_guc_ct_buffer *tx = &ct->ctbs.send;
	struct intel_guc_ct_buffer *rx = &ct->ctbs.recv;
	unsigned long flags;
	bool idle;

	spin_lock_irqsave(&tx->lock, flags);
	spin_lock(&rx->lock);
	spin_lock(&ct->requests.lock);
	if (capture)
		idle = !c->halt_epoch && ct->enabled && !(ct->rpm_epoch & 1) &&
		       ct->rpm_epoch < (u32)-2;
	else
		idle = (ct->rpm_epoch & 1) && ct->rpm_epoch == c->halt_epoch &&
		       tx->desc == c->halt_tx && rx->desc == c->halt_rx &&
		       tx->tail == c->halt_tail && rx->head == c->halt_head &&
		       tx->size == c->halt_tx_size && rx->size == c->halt_rx_size &&
		       rx->resv_space == c->halt_resv;
	idle = idle && !ct->opening && tx->desc && rx->desc &&
	       tx->desc != rx->desc && !tx->broken && !rx->broken &&
	       tx->tail < tx->size && rx->head < rx->size &&
	       rx->resv_space < rx->size &&
	       !READ_ONCE(tx->desc->status) && !READ_ONCE(rx->desc->status) &&
	       READ_ONCE(tx->desc->tail) == tx->tail &&
	       READ_ONCE(tx->desc->head) == tx->tail &&
	       READ_ONCE(rx->desc->head) == rx->head &&
	       READ_ONCE(rx->desc->tail) == rx->head &&
	       (u32)atomic_read(&rx->space) == rx->size - 1 - rx->resv_space &&
	       !atomic_read(&ct->requests.dispatching) &&
	       list_empty(&ct->requests.pending) &&
	       list_empty(&ct->requests.incoming);
	if (capture && idle) {
		c->halt_epoch = ct->rpm_epoch + 1;
		c->halt_tx = tx->desc;
		c->halt_rx = rx->desc;
		c->halt_tail = tx->tail;
		c->halt_head = rx->head;
		c->halt_tx_size = tx->size;
		c->halt_rx_size = rx->size;
		c->halt_resv = rx->resv_space;
	}
	spin_unlock(&ct->requests.lock);
	spin_unlock(&rx->lock);
	spin_unlock_irqrestore(&tx->lock, flags);
	return idle;
}

/* MIA access needs forcewake. After PM put only the CPU mappings and
 * host state can be checked. Never treat them as a new MIA sample. */
static bool check3_uc_held(struct i915n_check3 *c, struct intel_gt *gt, bool mmio)
{
	return (!mmio || check3_mia_reset(gt)) &&
	       intel_uc_uses_guc(&gt->uc) == !!c->halt_epoch &&
	       !intel_uc_uses_guc_submission(&gt->uc) && !intel_uc_uses_huc(&gt->uc) &&
	       !intel_uc_uses_guc_rc(&gt->uc) &&
	       !intel_uc_fw_is_loaded(&gt->uc.guc.fw) &&
	       !intel_guc_is_fw_running(&gt->uc.guc) &&
	       !READ_ONCE(gt->uc.guc.interrupts.enabled) &&
	       !READ_ONCE(gt->uc.guc.ct.enabled) &&
	       !READ_ONCE(gt->uc.guc.ct.opening) &&
	       !atomic_read(&gt->uc.guc.ct.requests.dispatching) &&
	       !atomic_read(&gt->uc.guc.outstanding_submission_g2h) &&
	       (!c->halt_epoch || check3_ct_idle_closed(c, &gt->uc.guc.ct, false));
}

static bool check3_workers_idle(struct intel_gt *gt)
{
	struct intel_guc *guc = &gt->uc.guc;
	unsigned int i, p;

	if (i915n_list_occupied(&guc->ct.requests.incoming) ||
	    i915n_list_occupied(&guc->ct.requests.pending) ||
	    i915n_list_occupied(&guc->submission_state.destroyed_contexts) ||
	    READ_ONCE(guc->submission_state.reset_fail_mask) ||
	    READ_ONCE(guc->tlb_pending) || READ_ONCE(guc->stalled_request) ||
	    READ_ONCE(guc->ct.opening) ||
	    atomic_read(&guc->outstanding_submission_g2h) ||
	    atomic_read(&guc->ct.requests.dispatching) ||
	    i915n_tasklet_in_flight(&guc->ct.receive_tasklet) ||
	    i915n_work_in_flight(&guc->ct.requests.worker) ||
	    i915n_work_in_flight(&guc->timestamp.work.work) ||
	    i915n_work_in_flight(&guc->submission_state.destroyed_worker) ||
	    i915n_work_in_flight(&guc->submission_state.reset_fail_worker) ||
	    i915n_work_in_flight(&guc->dead_guc_worker) ||
	    !llist_empty(&gt->watchdog.list) ||
	    i915n_work_in_flight(&gt->watchdog.work) ||
	    i915n_work_in_flight(&gt->requests.retire_work.work))
		return false;
	for (i = 0; i < I915_NUM_ENGINES; i++) {
		struct intel_engine_cs *engine = gt->engine[i];
		struct intel_breadcrumbs *b;
		struct intel_engine_execlists *el;
		struct i915_request * const *active;
		struct i915_sched_engine *sched;

		if (!engine)
			continue;
		sched = READ_ONCE(engine->sched_engine);
		b = READ_ONCE(engine->breadcrumbs);
		el = &engine->execlists;
		active = READ_ONCE(el->active);
		/* CSB completion advances active, leaving stale pointers
		 * behind that cursor. Promotion clears only pending[0].
		 * A cursor into pending marks a transition, never idle.
		 */
		for (p = 0; p < ARRAY_SIZE(el->inflight); p++)
			if (active == &el->inflight[p])
				break;
		if (p == ARRAY_SIZE(el->inflight) || READ_ONCE(el->inflight[p]) ||
		    READ_ONCE(el->pending[0]) || READ_ONCE(el->active) != active ||
		    READ_ONCE(el->error_interrupt) || READ_ONCE(el->virtual.rb_root.rb_node))
			return false;
		if (!sched || i915n_tasklet_in_flight(&sched->tasklet) ||
		    READ_ONCE(sched->requests.next) != &sched->requests ||
		    READ_ONCE(sched->hold.next) != &sched->hold ||
		    READ_ONCE(engine->retire) ||
		    i915n_work_in_flight(&engine->retire_work) ||
		    (b && (READ_ONCE(b->irq_armed) ||
		    atomic_read(&b->signaler_active) ||
		    !llist_empty(&b->signaled_requests) ||
		    i915n_list_occupied(&b->signalers) ||
		    i915n_work_in_flight(&b->irq_work.work))))
			return false;
		for (p = 0; p < 2 * EXECLIST_MAX_PORTS; p++)
			if (READ_ONCE(engine->execlists.i915n_post[p]) ||
			    READ_ONCE(engine->execlists.i915n_reset_post[p]))
				return false;
	}
	return true;
}

/* Close an auxiliary GuC transport only when it has no outstanding
 * users. Scheduling, HuC and power-control clients have their own
 * shutdown protocols. Never reset a sharing firmware domain here.
 */
static int check3_aux_stop(struct i915n_check3 *c, struct intel_gt *gt)
{
	struct intel_guc *guc = &gt->uc.guc;
	int err;

	if (!intel_uc_uses_guc(&gt->uc) || c->aux_stopped || c->halted)
		return check3_uc_held(c, gt, true) ? 0 : -EIO;
	if (intel_uc_uses_huc(&gt->uc) || intel_uc_uses_guc_submission(&gt->uc) ||
	    intel_uc_uses_guc_rc(&gt->uc) || !intel_guc_is_fw_running(guc) ||
	    !guc->interrupts.disable || !READ_ONCE(guc->ct.enabled) ||
	    READ_ONCE(guc->ct.opening) || READ_ONCE(guc->tlb_pending) ||
	    READ_ONCE(guc->stalled_request) || READ_ONCE(gt->reset.flags) ||
	    i915n_owner_status(gt->i915, 0) || !check3_workers_idle(gt))
		return -EIO;

	/* Both CT queues and their shadow indices must be consistent.
	 * The odd epoch closes new CT traffic under the queue locks. */
	if (!check3_ct_idle_closed(c, &guc->ct, true))
		return -EIO;
	err = intel_guc_ct_rpm_check(&guc->ct, true);
	if (err)
		return err < 0 ? err : -EIO;
	if (i915n_owner_status(gt->i915, 0) ||
	    READ_ONCE(guc->ct.rpm_epoch) != c->halt_epoch ||
	    !check3_workers_idle(gt))
		return -EIO;
	intel_guc_disable_interrupts(guc);
	if (READ_ONCE(guc->interrupts.enabled) ||
	    i915n_owner_status(gt->i915, 0) || READ_ONCE(gt->reset.flags) ||
	    !READ_ONCE(guc->ct.enabled) || !check3_workers_idle(gt) ||
	    !check3_ct_idle_closed(c, &guc->ct, false))
		return -EIO;
	err = intel_reset_guc(gt);
	if (err)
		return err < 0 ? err : -EIO;
	if (i915n_owner_status(gt->i915, 0) || !check3_workers_idle(gt))
		return -EIO;
	/* Record the hardware result only after reading back MIA. Do not
	 * discard any request, mapping, CT storage or firmware object. */
	if (!check3_mia_reset(gt))
		return -EIO;
	intel_uc_fw_sanitize(&guc->fw);
	intel_guc_ct_sanitize(&guc->ct);
	if (!check3_uc_held(c, gt, true))
		return -EIO;
	c->aux_stopped = true;
	return 0;
}

/* A quiet retire queue does not prove that the timeout, heartbeat,
 * runtime-PM and reset producers have gone away. Check the real PM
 * state before touching their timers and again after the last put. */
static bool check3_parked(struct intel_gt *gt)
{
	unsigned int i;

	if (intel_gt_pm_is_awake(gt) || READ_ONCE(gt->awake) ||
	    atomic_read(&gt->user_wakeref) || atomic_read(&gt->wakeref.count) ||
	    i915n_work_in_flight(&gt->wakeref.work.work) ||
	    i915n_work_in_flight(&gt->wedge) ||
	    intel_rps_is_active(&gt->rps) || i915n_work_in_flight(&gt->rps.work))
		return false;
	for (i = 0; i < I915_NUM_ENGINES; ++i) {
		struct intel_engine_cs *engine = gt->engine[i];

		if (engine && (intel_engine_pm_is_awake(engine) ||
		    atomic_read(&engine->wakeref.count) ||
		    i915n_work_in_flight(&engine->wakeref.work.work) ||
		    i915n_work_in_flight(&engine->heartbeat.work.work) ||
		    READ_ONCE(engine->heartbeat.systole) ||
		    !llist_empty(&engine->barrier_tasks)))
			return false;
	}
	return true;
}

static int check3_park(struct intel_gt *gt)
{
	unsigned int i;

	if (gt->submission_method != INTEL_SUBMISSION_ELSP || !check3_parked(gt))
		return -EBUSY;
	/* Admission has been sealed and all engines just validated. Never
	 * discard parked requests in order to manufacture an idle result. */
	cancel_delayed_work_sync(&gt->requests.retire_work);
	timer_shutdown_sync(&gt->rps.timer);
	for (i = 0; i < I915_NUM_ENGINES; ++i) {
		struct intel_engine_cs *engine = gt->engine[i];

		if (!engine)
			continue;
		timer_shutdown_sync(&engine->execlists.timer);
		timer_shutdown_sync(&engine->execlists.preempt);
		cancel_delayed_work_sync(&engine->heartbeat.work);
	}
	if (!check3_parked(gt) || !check3_workers_idle(gt) ||
	    READ_ONCE(gt->reset.flags) || i915n_owner_status(gt->i915, 0))
		return -EIO;
	intel_rps_disable(&gt->rps);
	if (i915n_owner_status(gt->i915, 0))
		return -EIO;
	intel_rc6_disable(&gt->rc6);
	return !intel_rps_is_enabled(&gt->rps) && !gt->rc6.enabled &&
	       !i915n_owner_status(gt->i915, 0) ? 0 : -EIO;
}

static bool check3_forcewake_idle(struct intel_uncore *u)
{
	unsigned int i, seen = 0;

	if (!u->fw_domains || !u->fw_get_funcs || READ_ONCE(u->fw_domains_active) ||
	    READ_ONCE(u->fw_domains_saved) || READ_ONCE(u->fw_domains_timer) ||
	    READ_ONCE(u->user_forcewake_count))
		return false;
	for (i = 0; i < FW_DOMAIN_ID_COUNT; ++i) {
		struct intel_uncore_forcewake_domain *d = u->fw_domain[i];

		if (!d)
			continue;
		if (d->id != i || d->mask != BIT(i) || d->uncore != u ||
		    READ_ONCE(d->wake_count) || hrtimer_active(&d->timer))
			return false;
		seen |= d->mask;
	}
	return seen == u->fw_domains;
}


/* Serialized removal still owns all GT storage. No controller accesses
 * after the nexus transition. These observations can veto a receipt,
 * but cannot establish DMA IDLE or DRAIN on the owner's behalf. */
static bool check3_quiet(struct i915n_check3 *c)
{
	struct drm_i915_private *i915 = c->i915;
	struct i915n_lifetime *life = &i915->i915n;
	struct intel_gt *gt = READ_ONCE(i915->gt[0]);
	unsigned int i;

	if (!gt || !gt->uncore || gt->i915 != i915 || !c->halt_generation ||
	    c->halt_generation != c->session.last.grant.generation ||
	    READ_ONCE(gt->info.engine_mask) != c->halt_mask ||
	    !c->stopping || !c->cpu_revoked || !READ_ONCE(life->closed) ||
	    !READ_ONCE(life->irq_ready) || READ_ONCE(life->irq_error) ||
	    atomic_read_acquire(&life->submission_gate) != I915N_SUBMIT_STOP ||
	    READ_ONCE(i915->irqs_enabled) || atomic_read_acquire(&i915->irq_gate))
		return false;
	for (i = 0; i < I915_NUM_ENGINES; i++) {
		struct intel_engine_cs *engine = READ_ONCE(gt->engine[i]);
		const struct i915n_stopped_engine *saved = &c->stopped[i];
		__typeof__(engine->sched_engine) sched;

		if (!!engine != !!(c->halt_mask & BIT(i)) || READ_ONCE(life->requests[0][i]))
			return false;
		if (!engine)
			continue;
		sched = READ_ONCE(engine->sched_engine);
		if (engine != saved->engine || engine->id != i ||
		    engine->gt != gt || engine->i915 != i915 ||
		    engine->class != saved->class_id || engine->uncore != gt->uncore ||
		    engine->mmio_base != saved->base || READ_ONCE(engine->retire) ||
		    !sched || sched != saved->scheduler ||
		    !i915_sched_engine_is_empty(sched) || sched != READ_ONCE(engine->sched_engine) ||
		    saved->resets != i915_reset_engine_count(&i915->gpu_error, engine))
			return false;
	}
	return check3_parked(gt) && check3_workers_idle(gt) &&
	       check3_forcewake_idle(gt->uncore) && check3_uc_held(c, gt, false) &&
	       !READ_ONCE(gt->reset.flags) && !intel_gt_is_wedged(gt) &&
	       i915_reset_count(&i915->gpu_error) == c->halt_seq &&
	       !READ_ONCE(i915->irqs_enabled) && !atomic_read_acquire(&i915->irq_gate);
}
#endif

static int check3_halt(struct i915n_check3 *c)
{
#ifdef I915N_DISPLAY
	return -EOPNOTSUPP;
#else
	struct drm_i915_private *i915 = c->i915;
	struct i915n_lifetime *life = &i915->i915n;
	struct intel_gt *gt = i915->gt[0];
	struct intel_engine_cs *engine;
	intel_wakeref_t wake;
	unsigned int i, pass;
	u32 mask;
	int err;

	if (!lkpi_pci_busmaster_owned(to_pci_dev(i915->drm.dev)))
		return -EBUSY; /* owner retries from the reserved thread */
	if (!c->stopping || !c->cpu_revoked || !c->session.live ||
	    !c->session.last.grant.generation ||
	    atomic_read_acquire(&life->submission_gate) != I915N_SUBMIT_STOP ||
	    !life->closed || life->phase != I915N_LIVE || !life->mmio_ready ||
	    !life->irq_ready || life->irq_error || life->gt[0] != I915N_GT_READY ||
	    !gt || gt->i915 != i915 || gt->info.id || !gt->uncore ||
	    GRAPHICS_VER(i915) != 12 || !IS_ALDERLAKE_P(i915) ||
	    intel_uc_uses_guc_submission(&gt->uc) || intel_uc_uses_huc(&gt->uc) ||
	    intel_uc_uses_guc_rc(&gt->uc) ||
	    intel_gt_is_wedged(gt) || READ_ONCE(gt->reset.flags) ||
	    lkpi_pci_io_closed(to_pci_dev(i915->drm.dev)) ||
	    i915n_owner_status(i915, 0))
		return -EIO;
	for (i = 1; i < I915_MAX_GT; i++)
		if (i915->gt[i] || life->gt[i] != I915N_GT_NONE)
			return -EOPNOTSUPP;
	mask = gt->info.engine_mask;
	if (!(mask & BIT(RCS0)) || I915_NUM_ENGINES > ARRAY_SIZE(c->stopped))
		return -EIO;
	if (!c->halted) {
		c->halt_mask = mask;
		c->halt_seq = i915_reset_count(&i915->gpu_error);
		c->halt_generation = c->session.last.grant.generation;
	}
	wake = intel_runtime_pm_get_if_in_use(&i915->runtime_pm);
	if (!wake)
		return -EBUSY;
	err = i915n_irq_stop(i915);
	if (err)
		goto put;
	if (!check3_stop_guard(c, gt)) {
		err = -EIO;
		goto put;
	}
	intel_uncore_forcewake_get(gt->uncore, FORCEWAKE_ALL);
	/* Pass 0 validates the entire engine set. Stop each streamer in
	 * pass 1 and resample all rings in pass 2. GGTT restore and the
	 * TLB invalidation can take time. In pass 3 verify the same rings
	 * after both operations while forcewake is still held. A retry
	 * may neither reissue STOP nor establish a new baseline. */
	for (pass = 0; pass < 4; pass++) {
		u32 seen = 0;

		err = -EIO;
		if (!check3_stop_guard(c, gt) || !check3_workers_idle(gt) ||
		    (pass && !check3_uc_held(c, gt, true)))
			goto out;
		for (i = 0; i < I915_NUM_ENGINES; i++) {
			struct i915n_stopped_engine *saved = &c->stopped[i];
			__typeof__(engine->sched_engine) sched;

			engine = READ_ONCE(gt->engine[i]);
			if (!engine)
				continue;
			sched = READ_ONCE(engine->sched_engine);
			if (engine->id != i || engine->class >= MAX_ENGINE_CLASS ||
			    !(mask & BIT(i)) ||
			    engine->gt != gt || engine->i915 != i915 ||
			    engine->uncore != gt->uncore || !engine->mmio_base ||
			    !sched ||
			    !i915_sched_engine_is_empty(sched) || sched != READ_ONCE(engine->sched_engine) ||
			    READ_ONCE(engine->retire) || READ_ONCE(life->requests[0][i]) ||
			    i915n_owner_status(i915, 0) || READ_ONCE(gt->reset.flags))
				goto out;
			seen |= BIT(i);
			if (!pass && !c->halted) {
				saved->engine = engine;
				saved->scheduler = sched;
				saved->class_id = engine->class;
				saved->base = engine->mmio_base;
				saved->resets = i915_reset_engine_count(&i915->gpu_error, engine);
			}
			if (saved->engine != engine || saved->class_id != engine->class ||
			    saved->scheduler != READ_ONCE(engine->sched_engine) ||
			    saved->base != engine->mmio_base ||
			    saved->resets != i915_reset_engine_count(&i915->gpu_error, engine))
				goto out;
			if (!pass)
				continue;
			if (pass == 1 && !c->halted) {
				int stop = intel_engine_stop_cs(engine);

				if (stop) {
					err = stop < 0 ? stop : -EIO;
					goto out;
				}
			}
			if (!check3_stop_guard(c, gt) ||
			    !check3_ring_stopped(engine, saved, pass == 1 && !c->halted))
				goto out;
		}
		if (mask != seen || !check3_stop_guard(c, gt))
			goto out;
		if (!pass) {
			err = check3_park(gt);
			if (err)
				goto out;
			err = check3_aux_stop(c, gt);
			if (err)
				goto out;
		} else if (pass >= 2) {
			if (!check3_uc_held(c, gt, true) || !check3_workers_idle(gt) ||
			    !check3_parked(gt) || !check3_stop_guard(c, gt))
				goto out;
			err = pass == 2 ? i915n_ggtt_restore(i915) : 0;
			if (err)
				goto out;
		}
	}
out:
	intel_uncore_forcewake_put(gt->uncore, FORCEWAKE_ALL);
	if (!err && !check3_stop_guard(c, gt))
		err = -EIO;
	if (!err)
		intel_uncore_forcewake_flush(gt->uncore, FORCEWAKE_ALL);
put:
	intel_runtime_pm_put(&i915->runtime_pm, wake);
	if (!err && (!check3_stop_guard(c, gt) || !check3_quiet(c) ||
	    !check3_stop_guard(c, gt)))
		err = -EIO;
	if (err)
		i915n_memory_fault(i915);
	else
		c->halted = true;
	return err;
#endif
}


static int check3_stop(void *arg, struct n150_c3_stop *stop)
{
	struct i915n_check3 *c = arg;

	struct drm_i915_private *i915 = c->i915;
	struct i915n_lifetime *life = &i915->i915n;
	struct pci_dev *d = to_pci_dev(i915->drm.dev);
	int err = -EBUSY;

	/* Terminal software cutoff. In-flight IO tickets must leave before
	 * starting the provider transition. No lock across CPU/GPU drains. */
	c->stopping = true;
	atomic_fetch_or(I915N_SUBMIT_STOP, &life->submission_gate);
	WRITE_ONCE(life->closed, true);
	i915->do_release = false;
#ifndef I915N_DISPLAY
	/* Close the separate private visitor even when CPU revoke waits,
	 * the session mutex is contended, or no generation was granted. */
	(void)lkpi_npe_cutoff(&i915->drm, 0);
#endif
	mutex_unlock(&c->lock);
	if (atomic_read_acquire(&life->submission_gate) != I915N_SUBMIT_STOP)
		goto out;
	if (!c->cpu_revoked) {
		err = life->gem_registered && life->revoke_mappings ?
			life->revoke_mappings(&i915->drm) : -EOPNOTSUPP;
		if (err)
			goto out;
		c->cpu_revoked = true;
	}
	/* Only the serialized PCI owner can revoke and release master. */
#ifndef I915N_DISPLAY
	err = lkpi_npe_cutoff(&i915->drm, c->session.last.grant.generation);
	if (err || !c->session.last.grant.generation) {
		if (!err)
			err = -EIO;
		goto out;
	}
#endif
	err = check3_halt(c);
	if (err)
		goto out;
#ifdef I915N_DISPLAY
	err = -EOPNOTSUPP;
#else
	/* Only the nexus may vouch for idle and drain. No owner-supplied
	 * flags, and never let this call cross a generation boundary. */
	err = lkpi_npe_quiesce(&i915->drm, c->session.last.grant.generation,
			       &stop->idle_generation, &stop->drain_generation);
	/* A successful nexus transition is already consumed. A late task
	 * invalidates the receipt without retrying the transition. */
	if (!err && check3_quiet(c))
		stop->flags = N150_C3_STOP_OK;
	else if (!err)
		*stop = (struct n150_c3_stop){0};
#endif
	if (!err && (!lkpi_pci_io_closed(d) || !lkpi_pci_unbind_ok(d) ||
		     lkpi_pci_busmaster_quarantined(d) || lkpi_pci_busmaster_owned(d) ||
		     i915n_release_blocked(i915))) {
		/* The owner already consumed STOP. Invalidate its receipt,
		 * not the completed transition. n150_check3_close seals the
		 * session and reports -EIO without ever replaying stop().
		 * No valid receipt is installed for check3_collect(). */
		*stop = (struct n150_c3_stop){0};
	}
out:
	mutex_lock(&c->lock);
	c->stopping = false;
	return err;
}

static const struct n150_check3_ops check3_ops = {
	.begin = check3_begin, .bind = check3_bind, .job = check3_job,
	.retired = check3_retired, .stop = check3_stop,
};

/* No release on a malformed or partial receipt. Retry is possible on EBUSY. */
static int check3_collect(struct i915n_check3 *c)
{
	if (!c->ctx)
		return 0;
	if (c->session.live || c->session.last.stop.flags != N150_C3_STOP_OK ||
	    !c->cpu_revoked || !lkpi_pci_io_closed(to_pci_dev(c->i915->drm.dev)) ||
	    i915n_release_blocked(c->i915))
		return -EIO;
	if (c->rq)
		i915_request_put(c->rq);
	if (c->obj) {
		i915_gem_object_unpin_pages(c->obj);
		i915_gem_object_put(c->obj);
	}
	i915_gem_context_put(c->ctx);
	c->rq = NULL;
	c->obj = NULL;
	c->ctx = NULL;
	return 0;
}

static int n150_check3_ioctl(struct drm_device *dev, void *data, struct drm_file *file)
{
	struct i915n_check3 *c = &to_i915(dev)->i915n.check3;
	struct n150_check3_frame *m = data;
	int err;

	if (drm_illumos_ioctl_user_cmd() != (u32)DRM_IOCTL_I915_N150_CHECK3 ||
	    !drm_is_render_client(file) || !file->driver_priv)
		return -EINVAL;
	if (!c->owner)
		return -EOPNOTSUPP;
	if (!mutex_trylock(&c->lock))
		return -EBUSY;
	if (c->stopping) {
		mutex_unlock(&c->lock);
		return -EBUSY;
	}
	err = -EPERM;
	if (m->op == N150_C3_BEGIN && !c->session.spent &&
	    !i915n_memory_closed(c->i915) && c->i915->i915n.phase == I915N_LIVE)
		c->file = file;
	if (c->file == file) {
		err = n150_check3_dispatch(&c->session, m, &check3_ops, c);
		if (!c->session.live) {
			int release = check3_collect(c);

			if (!err)
				err = release;
			c->file = NULL;
		}
	}
	mutex_unlock(&c->lock);
	return err;
}

/* Called by the owner's process-context watchdog independently of close. */
static int check3_close_file(struct drm_i915_private *i915, struct drm_file *file)
{
	struct i915n_check3 *c = &i915->i915n.check3;
	int err = 0;

	if (!c->owner)
		return 0;
	if (file)
		mutex_lock(&c->lock);
	else if (!mutex_trylock(&c->lock))
		return -EBUSY;
	if (c->stopping) {
		if (file && file == c->file)
			c->file = NULL;
		err = -EBUSY;
	} else if (!file || file == c->file) {
		err = n150_check3_close(&c->session, &check3_ops, c);
		c->file = NULL;
		if (!err)
			err = check3_collect(c);
	}
	mutex_unlock(&c->lock);
	return err;
}

/*
 * The independent owner may time out while the DRM thread holds c->lock
 * or before BEGIN returns. Close admission before trying that lock. An
 * absent session is not a successful STOP: there is then no generation
 * against which a hardware receipt could be checked.
 */
int i915n_check3_cancel(struct drm_i915_private *i915)
{
	struct i915n_lifetime *life = &i915->i915n;
	struct i915n_check3 *c = &life->check3;
	int err;

	if (!READ_ONCE(c->owner))
		return -ENODEV;

	atomic_fetch_or(I915N_SUBMIT_STOP, &life->submission_gate);
	WRITE_ONCE(life->closed, true);
	WRITE_ONCE(i915->do_release, false);
#ifndef I915N_DISPLAY
	/* Close the separate private visitor even when CPU revoke waits,
	 * the session mutex is contended, or no generation was granted. */
	(void)lkpi_npe_cutoff(&i915->drm, 0);
#endif
	err = check3_close_file(i915, NULL);
	if (err)
		return err;

	/* Verify under the session mutex, even when close or an earlier
	 * watchdog won the race. Never count lack of work as a drain. */
	if (!mutex_trylock(&c->lock))
		return -EBUSY;
	if (c->stopping || c->session.live ||
	    atomic_read_acquire(&life->submission_gate) != I915N_SUBMIT_STOP) {
		err = -EBUSY;
	} else if (!c->cpu_revoked || c->ctx || c->obj || c->rq || c->timeline ||
		   !c->session.last.grant.generation ||
		   c->session.last.stop.flags != N150_C3_STOP_OK ||
		   c->session.last.stop.reserved ||
		   c->session.last.stop.idle_generation != c->session.last.grant.generation ||
		   c->session.last.stop.drain_generation != c->session.last.grant.generation ||
		   i915n_release_blocked(i915)) {
		err = -EIO;
	}
	mutex_unlock(&c->lock);
	return err;
}
