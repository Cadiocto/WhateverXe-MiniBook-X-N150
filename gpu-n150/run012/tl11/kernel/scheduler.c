/* SPDX-License-Identifier: MIT
 * Host-only CSB, scheduler and CT regression. The driver owns the queues and
 * the tickets. IRQ delivery, firmware and MMIO are simulated in memory.
 */
#include "prefix.inc"
#include "gt/intel_context.h"
#include "gt/intel_timeline.h"

static struct intel_engine_cs engine;
static struct i915_sched_engine sched, guc_sched;
static struct intel_engine_execlists *el = &engine.execlists;
static struct intel_guc *guc = &instance.uc.guc;
static struct intel_guc_ct *ct = &instance.uc.guc.ct;
static struct i915_request rq[4];
static struct intel_context ctx[4];
static struct intel_timeline tl[4];
static struct guc_ct_buffer_desc tx;
static u32 commands[8], tail;
static u64 events[6];
enum point {
	NONE, READ_SECOND, DRAINED, RESET, DEQUEUE, TIMELINE, FIRST_PUT,
	UPDATE, DESCRIPTOR, GUC_LOOP, PM_GET, STATS, SPACE, BARRIER, CREDIT, REPLY
};
static enum point inject_at;
static int reads, elapsed, resets, dequeues, puts, queued, gets, depth;
static int descs, loads, kicks, enqueued, guc_loops, emptied, pm, probes, stats;
static int rearmed, no_ticket, credits, checks, successful;
static bool busy, awake;

static void observe(enum point p)
{
	if (!tickets)
		no_ticket++;
	if (p == NONE || p != inject_at)
		return;
	inject_at = NONE;
	cpu_err = -EBUSY;
	CHECK(retain(true, -EIO) == -EIO);
#ifndef BEFORE
	CHECK(live.i915n.stop_observed & I915N_STOP_SUBMIT);
#endif
}

static u64 read_event(u64 *entry)
{
	u64 event = *entry;
	*entry = ~0ULL;
	observe(++reads == 2 ? READ_SECOND : NONE);
	return event;
}

static void release(struct i915_request *request)
{
	CHECK(request == &rq[puts]);
	observe(++puts == 1 ? FIRST_PUT : NONE);
}

static bool room(void)
{
	checks++;
	observe(SPACE);
	return !busy;
}

static int respond(u32 *out)
{
	observe(REPLY);
	*out = FIELD_PREP(GUC_HXG_MSG_0_TYPE, GUC_HXG_TYPE_RESPONSE_SUCCESS);
	return 0;
}

#undef GEM_WARN_ON
#undef GEM_SHOW_DEBUG
#undef RQ_TRACE
#undef ENGINE_TRACE
#undef ENGINE_POSTING_READ
#undef GRAPHICS_VER
#undef GRAPHICS_VER_FULL
#undef __i915_request_is_complete
#undef rcu_read_lock
#undef rcu_read_unlock
#undef queue_work
#undef tasklet_hi_schedule
#undef writel
#undef trace_i915_request_out
#define GEM_WARN_ON(x) (x)
#define GEM_SHOW_DEBUG() false
#define RQ_TRACE(...) ((void)0)
#define ENGINE_TRACE(...) ((void)0)
#define ENGINE_POSTING_READ(...) observe(NONE)
#define GRAPHICS_VER(i) 12
#define GRAPHICS_VER_FULL(i) IP_VER(12, 0)
#define rcu_read_lock() (++depth)
#define rcu_read_unlock() (observe(NONE), --depth)
#define csb_read(e, p) read_event(p)
#define gen8_csb_parse(x) false
#define gen12_csb_parse(x) ((x) & 1)
#define xehp_csb_parse(x) false
#define trace_ports(...) ((void)0)
#define trace_i915_request_out(...) ((void)0)
#define ring_set_paused(...) observe(NONE)
#define execlists_num_ports(e) 2
#define drm_clflush_virt_range(...) observe(DRAINED)
#define lrc_runtime_start(c) ((void)0)
#define lrc_runtime_stop(c) ((void)0)
#define new_timeslice(e) ((void)0)
#define preempt_timeout(e) false
#define cancel_timer(t) ((void)0)
#define set_timer_ms(t, n) ((void)0)
#define execlists_reset(e, m) ((void)(m), ++resets, observe(RESET))
#define execlists_dequeue_irq(e) (++dequeues, observe(DEQUEUE))
#define start_timeslice(e) (++elapsed, observe(NONE))
#define intel_timeline_is_last(t, r) true
#define __i915_request_is_complete(r) true
#define intel_timeline_get(t) (++gets, observe(TIMELINE))
#define queue_work(...) (++queued)
#define __execlists_schedule_out(r, c) ((c)->inflight = NULL)
#define i915_request_put(r) release(r)
#define execlists_update_context(r) (observe(UPDATE), 0x1234ULL)
#define write_desc(e, d, n) ((void)(d), ++descs, observe(DESCRIPTOR))
#define writel(...) (++loads, observe(NONE))
#define ancestor_on_hold(e, r) false
#define i915_request_set_hold(r) CHECK(0)
#define queue_request(e, r) (++enqueued)
#define submit_queue(e, r) true
#define tasklet_hi_schedule(t) (++kicks, observe(NONE))

#undef xa_for_each
#undef intel_runtime_pm_get_if_active
#undef intel_runtime_pm_put
#undef mod_delayed_work
#define guc_dequeue_one_context(g) (observe(GUC_LOOP), ++guc_loops < 2)
#define i915_sched_engine_reset_on_empty(s) (++emptied, observe(NONE))
#define intel_runtime_pm_get_if_active(r) (++probes, observe(PM_GET), \
	awake ? (++pm, (void *)&live) : NULL)
#define intel_runtime_pm_put(r, w) (--pm)
#define intel_gt_reset_trylock(g, s) 0
#define intel_gt_reset_unlock(g, s) ((void)0)
#define __update_guc_busyness_stats(g) (++stats, observe(STATS))
#define xa_for_each(x, i, c) for ((i) = 0; (i) < 1; (i)++)
#define guc_context_update_stats(c) (++stats)
#define mod_delayed_work(...) (++rearmed)

#undef ct_write
#undef has_room_nb
#undef h2g_has_room
#undef g2h_reserve_space
#undef g2h_release_space
#undef wait_for_ct_request_update
#undef msleep_interruptible
#define CT_DEAD(...) ((void)0)
#define intel_guc_write_barrier(g) observe(BARRIER)
#define has_room_nb(...) (room() ? 0 : -EBUSY)
#define h2g_has_room(...) room()
#define g2h_reserve_space(...) (++credits, observe(CREDIT))
#define g2h_release_space(...) (--credits)
#define wait_for_ct_request_update(c, r, s) respond(s)
#define msleep_interruptible(...) ({ CHECK(!tickets); 1; })
#include "scheduler.inc"

static void prepare(enum point p)
{
	setup();
	cpu_err = -EBUSY;
	live.i915n.requests[0][0] = NULL;
	memset(&engine, 0, sizeof(engine));
	memset(&sched, 0, sizeof(sched));
	INIT_LIST_HEAD(&sched.requests);
	INIT_LIST_HEAD(&sched.hold);
	memset(&guc_sched, 0, sizeof(guc_sched));
	memset(ctx, 0, sizeof(ctx));
	memset(tl, 0, sizeof(tl));
	memset(events, 0, sizeof(events));
	memset(&tx, 0, sizeof(tx));
	engine.i915 = &live;
	engine.gt = &instance;
	engine.sched_engine = &sched;
	sched.private_data = &engine;
	guc->sched_engine = &guc_sched;
	guc_sched.private_data = guc;
	instance.engine[0] = &engine;
	el->active = el->inflight;
	el->csb_status = events;
	el->csb_write = &tail;
	el->csb_size = ARRAY_SIZE(events);
	el->ctrl_reg = &tail;
	tail = 2;
	for (unsigned n = 0; n < ARRAY_SIZE(rq); ++n) {
		ctx[n].engine = &engine;
		ctx[n].inflight = ptr_inc(&engine);
		ctx[n].timeline = &tl[n];
		rq[n].engine = &engine;
		rq[n].i915 = &live;
		rq[n].context = &ctx[n];
		if (n < 2)
			el->inflight[n] = &rq[n];
	}
	ct->ctbs.send.desc = &tx;
	ct->ctbs.send.cmds = commands;
	ct->ctbs.send.size = ARRAY_SIZE(commands);
	atomic_set(&ct->ctbs.send.space, ARRAY_SIZE(commands) - 1);
	reads = elapsed = resets = dequeues = puts = queued = gets = depth = 0;
	descs = loads = kicks = enqueued = guc_loops = emptied = pm = probes = stats = 0;
	rearmed = no_ticket = credits = checks = 0;
	busy = false;
	awake = true;
	inject_at = p;
}

static void verify(void)
{
	CHECK(inject_at == NONE && !depth && !pm && !tickets);
	CHECK(list_empty(&ct->requests.pending));
	CHECK(!(atomic_read(&live.i915n.submission_gate) & I915N_SUBMIT_USERS));
#ifndef BEFORE
	CHECK(!no_ticket);
#endif
	if (fault) {
		cpu_err = 0;
		CHECK(retain(true, 0) == -EIO);
		CHECK(retain(true, 0) == -EIO);
		CHECK(unloads == 2 && !live.do_release && !tickets);
		CHECK(live.i915n.primary_error == -EIO);
	}
	successful++;
}

static void check_csb(void)
{
	prepare(NONE);
	events[1] = 1;
	el->pending[0] = &rq[2];
	el->pending[1] = &rq[3];
	tail = 3;
	execlists_submission_tasklet(&sched.tasklet);
	CHECK(reads == 3 && puts == 4 && !*el->active && !el->pending[0]);
	CHECK(dequeues == 1 && elapsed == 1);
#ifndef BEFORE
	CHECK(gets == 4 && queued == 1);
	for (int n = 0; n < 4; n++)
		CHECK(!el->i915n_post[n] && !ctx[n].inflight);
#endif
	verify();
	prepare(NONE);
	CHECK(retain(true, -EIO) == -EIO);
	el->error_interrupt = ERROR_CSB;
	execlists_submission_tasklet(&sched.tasklet);
	__execlists_kick(el);
	execlists_submit_request(&rq[0]);
	host_printf("late CSB reads=%d resets=%d dequeue=%d puts=%d kicks=%d\n",
		    reads, resets, dequeues, puts, kicks);
#ifdef BEFORE
	CHECK(reads == 2 && resets == 1 && dequeues == 1 && puts == 2 && kicks == 2);
#else
	CHECK(!reads && !resets && !dequeues && !puts && !kicks && !enqueued);
	CHECK(el->error_interrupt == ERROR_CSB && !el->csb_head);
#endif
	verify();
#ifndef BEFORE
	for (int p = READ_SECOND; p <= FIRST_PUT; p++) {
		prepare(p);
		el->error_interrupt = ERROR_CSB;
		execlists_submission_tasklet(&sched.tasklet);
		CHECK(reads == 2 && resets == (p >= RESET) && dequeues == (p >= DEQUEUE));
		CHECK(elapsed == (p > DEQUEUE) && puts == (p == FIRST_PUT));
		CHECK(gets == (p >= TIMELINE) && queued == (p == FIRST_PUT));
		CHECK((live.i915n.stop_observed & (I915N_STOP_WORK | I915N_STOP_REQUEST))
		      == (I915N_STOP_WORK | I915N_STOP_REQUEST));
		if (p == TIMELINE)
			CHECK(engine.retire == &tl[0] && tl[0].retire);
		for (int n = 0; n < 2; n++) {
			bool detached = p != READ_SECOND || !n;
			CHECK(el->i915n_post[n] == (detached && n >= puts ? &rq[n] : NULL));
			CHECK(!!ctx[n].inflight == (n >= puts));
		}
		if (p == READ_SECOND)
			CHECK(*el->active == &rq[1]);
		execlists_submission_tasklet(&sched.tasklet);
		CHECK(reads == 2 && puts == (p == FIRST_PUT));
		verify();
	}
#endif
}
static void check_ports(void)
{
	for (int p = UPDATE; p <= DESCRIPTOR; p++) {
		prepare(p);
		el->pending[1] = &rq[1];
		execlists_submit_ports(&engine);
#ifdef BEFORE
		CHECK(descs == 2 && loads == 1);
#else
		CHECK(descs == (p == DESCRIPTOR) && !loads);
#endif
		CHECK(el->pending[1] == &rq[1]);
		verify();
	}
	prepare(NONE);
	el->pending[0] = &rq[0];
	execlists_submit_ports(&engine);
	execlists_submit_request(&rq[1]);
	CHECK(descs == 2 && loads == 1 && enqueued == 1 && kicks == 1);
	verify();
}

static void check_guc(void)
{
	prepare(NONE);
	guc_submission_tasklet(&guc_sched.tasklet);
	guc_timestamp_ping(&guc->timestamp.work.work);
	CHECK(guc_loops == 2 && emptied == 1 && stats == 2 && rearmed == 1);
	verify();

	prepare(NONE);
	awake = false;
	guc_timestamp_ping(&guc->timestamp.work.work);
	CHECK(probes == 1 && !stats && !rearmed);
	verify();

	prepare(NONE);
	CHECK(retain(true, -EIO) == -EIO);
	guc_submission_tasklet(&guc_sched.tasklet);
	guc_timestamp_ping(&guc->timestamp.work.work);
	host_printf("late GuC reset=%d PM probes=%d stats=%d\n", emptied, probes, stats);
	CHECK(!guc_loops && !rearmed);
#ifdef BEFORE
	CHECK(emptied == 1 && probes == 1 && stats == 2);
#else
	CHECK(!emptied && !probes && !stats);
#endif
	verify();

#ifndef BEFORE
	prepare(GUC_LOOP);
	guc_submission_tasklet(&guc_sched.tasklet);
	CHECK(guc_loops == 1 && !emptied);
	verify();
	for (int p = PM_GET; p <= STATS; p++) {
		prepare(p);
		guc_timestamp_ping(&guc->timestamp.work.work);
		CHECK(probes == 1 && !rearmed && stats == (p == STATS));
		verify();
	}
#endif
}

static int send_ct(bool nb)
{
	u32 status = 0;
	return nb ? intel_guc_ct_send_nb_epoch(ct, 0, action, 1, 0) :
		ct_send(ct, 0, action, 1, NULL, 0, &status);
}

static void check_ct(void)
{
	for (int nb = 0; nb < 2; nb++) {
		prepare(NONE);
		CHECK(!send_ct(nb) && checks == 1 && tx.tail == 2 && doorbells == 1);
		CHECK(credits == nb);
		verify();
		prepare(NONE);
		busy = true;
		CHECK(send_ct(nb) == (nb ? -EBUSY : -EINTR));
		CHECK(!tx.tail && !doorbells && !credits);
		verify();
		for (int p = SPACE; p <= (nb ? CREDIT : REPLY); p++) {
			prepare(p);
			int result = send_ct(nb);
			host_printf("CT nb=%d phase=%d rc=%d tail=%u ring=%d unguarded=%d\n",
				    nb, p, result, tx.tail, doorbells, no_ticket);
#ifdef BEFORE
			if (p == SPACE && !nb) {
				CHECK(result == -ENODEV && !tx.tail && !doorbells && no_ticket);
			} else {
				CHECK(!result && tx.tail == 2 && doorbells == 1);
			}
#else
			CHECK(result == -ENODEV && tx.tail == (p >= CREDIT ? 2 : 0));
			CHECK(doorbells == (p == REPLY) && credits == (p >= CREDIT));
			if (!nb && p >= BARRIER)
				CHECK(live.i915n.stop_observed & I915N_STOP_GUC);
#endif
			verify();
		}
	}
}

static void check_pending(void)
{
#ifndef BEFORE
	for (int p = 0; p < 6; p++) {
		prepare(NONE);
#ifdef HAVE_CHECK3_WORKERS
		el->active = &el->inflight[EXECLIST_MAX_PORTS];
		CHECK(check3_workers_idle(&instance));
#endif
		switch (p) {
		case 0: ct->receive_tasklet.state = BIT(TASKLET_STATE_SCHED); break;
		case 1: ct->receive_tasklet.state = BIT(TASKLET_STATE_RUN); break;
		case 2: atomic_long_set(&ct->receive_tasklet.lkpi_work.data,
					BIT(WORK_STRUCT_PENDING_BIT)); break;
		case 3: atomic_long_set(&guc->timestamp.work.work.data,
					BIT(WORK_STRUCT_RUNNING_BIT)); break;
		case 4: sched.tasklet.state = BIT(TASKLET_STATE_SCHED); break;
		case 5: el->i915n_reset_post[3] = &rq[3]; break;
		}
#ifdef HAVE_CHECK3_WORKERS
		CHECK(!check3_workers_idle(&instance));
#endif
		CHECK(retain(true, -EIO) == -EIO);
		CHECK(live.i915n.stop_observed & I915N_STOP_WORK);
		CHECK(!!(live.i915n.stop_observed & I915N_STOP_GUC) == (p < 4));
		CHECK(!!(live.i915n.stop_observed & I915N_STOP_REQUEST) == (p == 5));
		verify();
	}
#ifdef HAVE_CHECK3_WORKERS
	/* Already retired ports and old pending[1] can retain stale
	 * values. Only the current cursor and pending[0] own requests.
	 */
	prepare(NONE);
	CHECK(!check3_workers_idle(&instance));
	el->active = &el->inflight[1];
	CHECK(!check3_workers_idle(&instance));
	el->active = &el->inflight[EXECLIST_MAX_PORTS];
	el->pending[1] = &rq[3];
	CHECK(check3_workers_idle(&instance));
	el->pending[0] = &rq[2];
	CHECK(!check3_workers_idle(&instance));
	el->pending[0] = NULL;
	el->active = el->pending;
	CHECK(!check3_workers_idle(&instance));
	el->active = NULL;
	CHECK(!check3_workers_idle(&instance));
	el->active = &el->inflight[EXECLIST_MAX_PORTS];
	el->error_interrupt = ERROR_CSB;
	CHECK(!check3_workers_idle(&instance));
	el->error_interrupt = 0;
	el->virtual.rb_root.rb_node = &sched.default_priolist.node;
	CHECK(!check3_workers_idle(&instance));
	el->virtual.rb_root.rb_node = NULL;
	sched.hold.next = &rq[0].sched.link;
	CHECK(!check3_workers_idle(&instance));
	INIT_LIST_HEAD(&sched.hold);
	sched.requests.next = &rq[1].sched.link;
	CHECK(!check3_workers_idle(&instance));
	INIT_LIST_HEAD(&sched.requests);
	CHECK(check3_workers_idle(&instance));
	host_printf("CHECK-3 active, pending, held and virtual requests veto idle\n");
#endif
#endif
}

int main(void)
{
	check_csb();
	check_ports();
	check_guc();
	check_ct();
	check_pending();
	host_printf("CPU scheduler scenarios verified: %d\n", successful);
	return 0;
}
