/* Host-only fault injection at actual callback boundaries. No device I/O. */
#include "prefix.inc"
enum point { NONE, TIMER, WORKER, COMPLETE, DISARM, SIGNAL, ENQUEUE, REARM };
static enum point at;
static int unpins, disarms;
static void inject(enum point where)
{
    if (at != where)
        return;
    at = NONE;
    CHECK(tickets > 0);
    cpu_err = -EBUSY;
    CHECK(retain(true, -EIO) == -EIO);
    CHECK(live.i915n.stop_observed & I915N_STOP_SUBMIT);
}
#undef i915_request_completed
#undef __i915_request_is_complete
#undef __rq_cancel_watchdog
#undef i915_request_signaled
#undef dma_fence_signal_locked
#undef spin_lock_irq
#undef spin_unlock_irq
#define spin_lock_irq(l) ((void)0)
#define spin_unlock_irq(l) ((void)0)
#undef intel_context_unpin
#undef intel_timeline_get
#undef queue_delayed_work
#define i915_request_completed(r) (inject(TIMER), inject(WORKER), mock_done)
#define __i915_request_is_complete(r) (inject(COMPLETE), mock_done)
#define __rq_cancel_watchdog(r) (++disarms, inject(DISARM))
#define i915_request_signaled(r) (at != SIGNAL)
#define dma_fence_signal_locked(f) inject(SIGNAL)
#define intel_context_unpin(c) (++unpins)
#define intel_timeline_get(t) (++gets_tl, inject(ENQUEUE))
#define queue_delayed_work(...) (inject(REARM), ++delayed)
#include "retire.inc"
#include "setup.inc"

static void start(enum point where)
{
    prepare_ring();
    unpins = disarms = 0;
    at = where;
}

static void retry(void)
{
    CHECK(at == NONE && tickets == 0 && fault && !live.do_release && unloads == 1);
    cpu_err = 0;
    CHECK(retain(true, 0) == -EIO && unloads == 2);
    CHECK(retain(true, 0) == -EIO && unloads == 2);
    CHECK(live.i915n.revoke_error == -EBUSY && !atomic_read(&live.i915n.revoke_retry));
    CHECK(!i915n_submission_enter(&live) && !tickets && !live.do_release);
}

int main(void)
{
    for (int done = 0; done <= 1; done++) {
        start(TIMER);
        mock_done = done;
        CHECK(__rq_watchdog_expired(&pending.watchdog.timer) == HRTIMER_NORESTART);
        host_printf("expiry done=%d queued=%d put=%d\n", done, queued, puts_seen);
#ifdef TL11
        CHECK(!queued && !puts_seen && instance.watchdog.list.first == &pending.watchdog.link);
#else
        CHECK(queued == 1-done && puts_seen == done);
#endif
        retry();
    }
    start(WORKER);
    mock_done = false;
    llist_add(&pending.watchdog.link, &instance.watchdog.list);
    intel_gt_watchdog_work(&instance.watchdog.work);
    host_printf("worker cancelled=%d put=%d\n", cancelled, puts_seen);
    CHECK(!puts_seen && instance.watchdog.list.first == &pending.watchdog.link);
#ifdef TL11
    CHECK(!cancelled);
#else
    CHECK(cancelled == 1);
#endif
    retry();

    for (int p = COMPLETE; p <= SIGNAL; p++) {
        start(p);
        int rc = wait_for_space(&ring, &tl, 128);
        host_printf("ring point=%d rc=%d removed=%d unpin=%d put=%d\n",
                    p, rc, removed, unpins, puts_seen);
#ifdef TL11
        CHECK(rc == -EIO && !unpins && !removed && !puts_seen && !list_empty(&tl.requests));
        CHECK(disarms == (p != COMPLETE));
        CHECK(p == SIGNAL || ring.head == 64);
#else
        CHECK(!rc && unpins == 1 && removed == 1 && puts_seen == 1 && list_empty(&tl.requests));
#endif
        retry();
    }
    start(ENQUEUE);
    intel_engine_add_retire(&engine, &tl);
    host_printf("timeline queued=%d gets=%d puts=%d\n", queued, gets_tl, puts_tl);
    CHECK(engine.retire == &tl && tl.retire && gets_tl == 1 && !puts_tl);
#ifdef TL11
    CHECK(!queued);
#else
    CHECK(queued == 1);
#endif
    retry();

    start(REARM);
    retire_work_handler(&instance.requests.retire_work.work);
    host_printf("delayed=%d retire=%d\n", delayed, retires);
    CHECK(delayed == 1);
#ifdef TL11
    CHECK(!retires);
#else
    CHECK(retires == 1);
#endif
    retry();
    return 0;
}
