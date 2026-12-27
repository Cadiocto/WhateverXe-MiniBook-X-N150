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
#include "retire.inc"

static void prepare_ring(void)
{
    setup();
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
