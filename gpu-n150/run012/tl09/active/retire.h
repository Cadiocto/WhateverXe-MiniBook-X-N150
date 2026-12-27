#include "gt/intel_ring.h"
#include "gt/intel_timeline.h"
static int puts_seen, removed, delayed, retires, waits_seen;
static bool mock_done, stop_while_waiting, final_signal;
static struct intel_ring ring;
static struct intel_timeline tl;
static struct intel_engine_cs engine;
static void remove_pending(struct i915_request *r) { CHECK(r == &pending); removed++; }
static long fake_wait(long n)
{
    waits_seen++;
    CHECK(n > 0 && waits_seen <= 2);
    if (stop_while_waiting) {
        CHECK(retain(true, -EIO) == -EIO);
        return final_signal || n == MAX_SCHEDULE_TIMEOUT ? 1 : -ETIME;
    }
    return 1;
}
#undef RQ_TRACE
#undef trace_i915_request_retire
#undef GEM_WARN_ON
#undef __i915_request_is_complete
#undef i915_request_timeline
#undef i915_request_completed
#undef i915_request_signaled
#define RQ_TRACE(...) ((void)0)
#define GEM_WARN_ON(c) (c)
#define __i915_request_is_complete(r) mock_done
#define i915_request_timeline(r) ((r)->timeline)
#define i915_request_signaled(r) true
#define trace_i915_request_retire(...) ((void)0)
#define i915_request_mark_complete(...) ((void)0)
#define __rq_cancel_watchdog(...) ((void)0)
#define __i915_request_fill(...) ((void)0)
#define intel_rps_dec_waiters(...) ((void)0)
#define intel_context_exit(...) ((void)0)
#define intel_context_unpin(...) ((void)0)
#define i915_sched_node_fini(...) ((void)0)
#define i915_request_put(...) (++puts_seen)
#define i915_request_wait(r,f,n) fake_wait(n)
#define queue_delayed_work(...) (++delayed)
#define intel_gt_retire_requests(...) (++retires)
/* The host has no IRQ or worker thread. Exercise the callbacks directly
 * with the actual lockless lists and count the scheduler and ref effects. */
static int queued, cancelled, gets_tl, puts_tl, walked;
static bool close_in_worker;
static void observe_callback(int *count)
{
    ++*count;
    if (close_in_worker) {
        close_in_worker = false;
        CHECK(retain(true, -EIO) == -EIO);
    }
}
#undef queue_work
#undef mutex_trylock
#undef rcu_read_lock
#undef rcu_read_unlock
#undef pr_notice
#undef dma_fence_driver_name
#undef dma_fence_timeline_name
#define i915_request_completed(r) mock_done
#define queue_work(...) (++queued)
#define intel_timeline_get(t) (++gets_tl)
#define intel_timeline_put(t) (++puts_tl)
#define retire_requests(t) observe_callback(&walked)
#define mutex_trylock(...) true
#define rcu_read_lock() ((void)0)
#define rcu_read_unlock() ((void)0)
#define dma_fence_driver_name(...) "test"
#define dma_fence_timeline_name(...) "test"
#define pr_notice(...) ((void)driver,(void)timeline)
#define i915_request_cancel(...) observe_callback(&cancelled)
#include "retire.inc"

static void prepare_ring(void)
{
    setup();
    close_in_worker = false;
    queued = cancelled = gets_tl = puts_tl = walked = 0;
    engine.i915 = &live;
    engine.gt = &instance;
    engine.retire = NULL;
    tl.retire = NULL;
    puts_seen = removed = waits_seen = delayed = retires = 0;
    final_signal = stop_while_waiting = false;
    mock_done = true;
    ring = (struct intel_ring){.head=64,.emit=0,.size=4096};
    engine.remove_active_request = remove_pending;
    engine.bind_context_ready = true;
    instance.engine[BCS0] = &engine;
    INIT_LIST_HEAD(&tl.requests);
    pending = (struct i915_request){
        .i915=&live,.engine=&engine,.ring=&ring,.timeline=&tl,.postfix=1024
    };
    list_add_tail(&pending.link, &tl.requests);
}
static void check_requests(void)
{
    prepare_ring();
    CHECK(intel_gt_is_bind_context_ready(&instance));
    intel_gt_unpark_requests(&instance);
    retire_work_handler(&instance.requests.retire_work.work);
    CHECK(delayed == 2 && retires == 1 && tickets==0);
    mock_done = false;
    CHECK(!i915_request_retire(&pending) && !tickets && !removed && !puts_seen);
    mock_done = true;
    CHECK(wait_for_space(&ring, &tl, 128) == 0 && ring.head == 1024);
    CHECK(puts_seen == 1 && removed == 1 && list_empty(&tl.requests) && !tickets);

    prepare_ring();
    CHECK(retain(true, -EIO)==-EIO);
    intel_gt_unpark_requests(&instance);
    retire_work_handler(&instance.requests.retire_work.work);
    CHECK(!delayed && !retires);
    bool ready = intel_gt_is_bind_context_ready(&instance);
    bool retired = i915_request_retire(&pending);
    host_printf("closed GT: bind ready=%u request retired=%u put=%d head=%u\n", ready, retired, puts_seen, ring.head);
#ifdef AFTER
    CHECK(!ready && !retired && !puts_seen && !removed && !list_empty(&tl.requests) && ring.head == 64);
#else
    CHECK(ready && retired && puts_seen && removed && list_empty(&tl.requests));
#endif

    prepare_ring();
    stop_while_waiting = true;
    int wait = wait_for_space(&ring, &tl, 128);
    host_printf("STOP while waiting for ring space: rc=%d retire=%d\n", wait, removed);
#ifdef AFTER
    CHECK(wait == -ENODEV && !removed && !puts_seen && ring.head == 64 && waits_seen == 1);
    prepare_ring();
    stop_while_waiting = final_signal = true;
    CHECK(wait_for_space(&ring, &tl, 128) == -EIO && !removed && !puts_seen && ring.head == 64);
    host_printf("STOP plus late signal: no ring reuse PASS\n");
#else
    CHECK(!wait && removed && puts_seen && waits_seen == 1);
#endif
}

static void check_deferred(void)
{
    prepare_ring();
    mock_done = false;
    CHECK(__rq_watchdog_expired(&pending.watchdog.timer) == HRTIMER_NORESTART);
    intel_engine_add_retire(&engine, &tl);
    intel_engine_add_retire(&engine, &tl); /* already owns one reference */
    CHECK(queued == 2 && gets_tl == 1 && engine.retire == &tl && !tickets);
    /* The old host entry iterator triggers UBSan even on a single node.
     * Exercise that callback on the fixed tree, including the empty wake. */
#ifdef AFTER
    intel_gt_watchdog_work(&instance.watchdog.work);
#endif
    engine_retire(&engine.retire_work);
#ifdef AFTER
    CHECK(puts_seen == 1 && cancelled == 1 && llist_empty(&instance.watchdog.list));
#endif
    CHECK(walked == 1 && puts_tl == 1 && !tl.retire && !engine.retire && !tickets);
#ifdef AFTER
    engine_retire(&engine.retire_work);
    intel_gt_watchdog_work(&instance.watchdog.work);
    CHECK(puts_tl == 1 && puts_seen == 1 && !tickets);
#endif

    prepare_ring();
    mock_done = false;
    __rq_watchdog_expired(&pending.watchdog.timer);
    intel_engine_add_retire(&engine, &tl);
    CHECK(retain(true, -EIO) == -EIO);
#ifdef AFTER
    intel_gt_watchdog_work(&instance.watchdog.work);
#endif
    engine_retire(&engine.retire_work);
    host_printf("STOP with queued workers: cancel=%d request_put=%d timeline_put=%d\n",
                cancelled, puts_seen, puts_tl);
#ifdef AFTER
    CHECK(!cancelled && !puts_seen && !walked && !puts_tl && !tickets);
    CHECK(instance.watchdog.list.first == &pending.watchdog.link);
    CHECK(engine.retire == &tl && tl.retire && gets_tl == 1);
    CHECK(live.i915n.stop_observed & I915N_STOP_WORK);
#else
    CHECK(walked == 1 && puts_tl == 1);
#endif

    for (int done = 0; done <= 1; done++) {
        prepare_ring();
        mock_done = done;
        CHECK(retain(true, -EIO) == -EIO);
        __rq_watchdog_expired(&pending.watchdog.timer);
        intel_engine_add_retire(&engine, &tl);
        host_printf("late expiry done=%d: queued=%d request_put=%d timeline_get=%d\n",
                    done, queued, puts_seen, gets_tl);
#ifdef AFTER
        CHECK(!queued && !puts_seen && !gets_tl && !tickets);
        CHECK(instance.watchdog.list.first == &pending.watchdog.link);
        CHECK(!tl.retire && !engine.retire);
#else
        CHECK(queued == 2-done && puts_seen == done && gets_tl == 1);
#endif
    }
#ifdef AFTER
    static struct intel_timeline older;
    prepare_ring();
    intel_engine_add_retire(&engine, &older);
    intel_engine_add_retire(&engine, &tl);
    close_in_worker = true;
    engine_retire(&engine.retire_work);
    CHECK(walked == 1 && gets_tl == 2 && !puts_tl && !tickets);
    CHECK(engine.retire == &tl && ptr_mask_bits(tl.retire, 1) == &older);
    CHECK(older.retire && !ptr_mask_bits(older.retire, 1));
    CHECK(live.i915n.stop_observed & I915N_STOP_SUBMIT);

    prepare_ring();
    mock_done = false;
    __rq_watchdog_expired(&pending.watchdog.timer);
    close_in_worker = true;
    intel_gt_watchdog_work(&instance.watchdog.work);
    CHECK(cancelled == 1 && !puts_seen && !tickets);
    CHECK(instance.watchdog.list.first == &pending.watchdog.link);
    host_printf("STOP during callbacks: retained tagged timeline chain and watchdog reference PASS\n");
#endif
}
