/* SPDX-License-Identifier: MIT */
/* Admission of delayed G2H and reset callbacks. RAM transport only. */
#include "prefix.inc"
#include "gt/intel_context.h"

static struct intel_guc_ct *ct = &instance.uc.guc.ct;
static struct intel_context ctx;
static int reads, queued, dispatches, tasklets, resets, releases, irqs, dropped;
static int stop_inside;
static unsigned char packet[3][256] __aligned(16);
static void count_dispatch(void)
{
    dispatches++;
    if (stop_inside == 1) {
        stop_inside = 0;
        CHECK(retain(true, -EIO) == -EIO);
    }
}
static irqreturn_t soft_irq(int irq, void *arg)
{
    CHECK(arg == &live);
    irqs++;
    if (stop_inside == 3)
        CHECK(retain(true, -EIO) == -EIO);
    return IRQ_HANDLED;
}
#undef queue_work
#undef mod_delayed_work
#undef tasklet_hi_schedule
#undef GEM_WARN_ON
#undef WARN
#undef with_intel_gt_pm
#undef for_each_engine_masked
#define ct_read(c,m) (CHECK_READ(c,m))
#define CHECK_READ(c,m) ({ \
    CHECK((c)==ct && reads<3); \
    *(m)=(void*)packet[reads++]; \
    (*(m))->size=GUC_CTB_MSG_MIN_LEN+1; \
    if (stop_inside==2) CHECK(retain(false,-ENXIO)==-ENXIO); \
    1; })
#define ct_handle_msg(c,m) CHECK(!ct_handle_event(c,m))
#define ct_free_msg(m) (++dropped)
#define ct_process_request(c,m) (count_dispatch(),0)
#define CT_DEAD(...) ((void)0)
#define queue_work(...) (++queued)
#define mod_delayed_work(...) (++queued)
#define tasklet_hi_schedule(...) (++tasklets)
#define GEM_WARN_ON(...) ((void)0)
#define WARN(...) ((void)0)
#define intel_gt_set_wedged(...) (++resets)
#define intel_gt_handle_error(...) (++resets)
#define intel_guc_is_ready(...) true
#define with_intel_gt_pm(gt,w) for ((w)=(void*)&live;(w);(w)=0)
#define deregister_destroyed_contexts(...) (++releases)
#define ce_to_guc(c) (&instance.uc.guc)
#define bypass_sched_disable(g,c) true
#define intel_context_sched_disable_unpin(c) (++releases)
#define do_sched_disable(...) (++releases)
#define for_each_engine_masked(e,g,m,i) if (0)
#define intel_guc_find_hung_context(...) ((void)0)
#define intel_irq_handler(d) soft_irq
#include "rx.inc"

static void ready(void)
{
    setup();
    INIT_LIST_HEAD(&ct->requests.incoming);
    instance.uc.guc.interrupts.enabled = true;
    atomic_set(&live.irq_gate, 1);
    ct->rpm_epoch = 2;
    reads=queued=dispatches=tasklets=resets=releases=irqs=dropped=stop_inside=0;
}

static void callbacks(void)
{
    struct intel_guc *guc=&instance.uc.guc;
    guc->submission_state.reset_fail_mask=1;
    guc_dead_worker_func(&guc->dead_guc_worker);
    guc_enable_busyness_worker(guc);
    __delay_sched_disable(&ctx.guc_state.sched_disable_delay_work.work);
    destroyed_worker_func(&guc->submission_state.destroyed_worker);
    reset_fail_worker_func(&guc->submission_state.reset_fail_worker);
}

int main(void)
{
    ready();
    CHECK(i915n_irq_dispatch(1,&live)==IRQ_HANDLED);
    callbacks();
    intel_guc_ct_event_handler(ct);
    ct_receive_tasklet_func(&ct->receive_tasklet);
    ct_incoming_request_worker_func(&ct->requests.worker);
    CHECK(queued==3 && !tickets && dispatches==2 && tasklets==2);
    CHECK(reads==2 && resets==2 && releases==2 && irqs==1 && !dropped);
    CHECK(list_empty(&ct->requests.incoming) && !atomic_read(&ct->requests.dispatching));

    ready();
    intel_guc_ct_event_handler(ct);
    CHECK(retain(true,-ENXIO)==-ENXIO);
    ct_receive_tasklet_func(&ct->receive_tasklet);
    ct_incoming_request_worker_func(&ct->requests.worker);
    callbacks();
    CHECK(i915n_irq_dispatch(1,&live)==IRQ_NONE);
    host_printf("post-STOP reads=%d dispatch=%d reset=%d release=%d queued=%d\n",
        reads-1, dispatches, resets, releases, queued-1);
#ifdef TL10
    CHECK(reads==1 && dispatches==0 && !resets && !releases && queued==1);
    CHECK(!list_empty(&ct->requests.incoming));
    CHECK(live.i915n.stop_observed & I915N_STOP_GUC);
    CHECK(instance.uc.guc.submission_state.reset_fail_mask==1);
#else
    CHECK(reads==2 && dispatches==2 && resets==2 && releases==2 && queued==3);
#endif
    CHECK(!tickets && live.i915n.scratch[0]==&scratch);
    ready();
    intel_guc_ct_event_handler(ct);
    ct->rpm_epoch+=2;
    ct_incoming_request_worker_func(&ct->requests.worker);
    host_printf("old epoch dispatched=%d fault=%d\n",dispatches,fault);
#ifdef TL10
    CHECK(!dispatches && fault && !list_empty(&ct->requests.incoming));
#else
    CHECK(dispatches==1 && !fault);
#endif
    ready();
    intel_guc_ct_event_handler(ct);
    intel_guc_ct_event_handler(ct);
    stop_inside=1;
    ct_incoming_request_worker_func(&ct->requests.worker);
    host_printf("STOP inside dispatch, consumed=%d tickets=%d\n",dispatches,tickets);
#ifdef TL10
    CHECK(dispatches==1 && !list_empty(&ct->requests.incoming));
    CHECK(live.i915n.stop_observed & I915N_STOP_SUBMIT);
#else
    CHECK(dispatches==2);
#endif
    CHECK(!tickets && !atomic_read(&ct->requests.dispatching));
    CHECK(retain(true,-EINVAL)==-EIO && unloads==1);
    ready();
    stop_inside=2;
    intel_guc_ct_event_handler(ct);
    host_printf("STOP inside RX, queued=%d tasklets=%d host drops=%d\n",queued,tasklets,dropped);
#ifdef TL10
    CHECK(!queued && !tasklets && dropped==1);
#else
    CHECK(queued==1 && tasklets==1 && !dropped);
#endif
    CHECK(!tickets && !atomic_read(&ct->requests.dispatching));
    ready();
    stop_inside=3;
    CHECK(i915n_irq_dispatch(1,&live)==IRQ_HANDLED);
    CHECK((live.i915n.stop_observed & I915N_STOP_IRQ) && !tickets);
    CHECK(atomic_read(&live.irq_gate)==1 && i915n_irq_dispatch(1,&live)==IRQ_NONE);
#ifdef TL10
    CHECK(live.i915n.stop_observed & I915N_STOP_SUBMIT);
    ready();
    ct->enabled=false;
    CHECK(i915n_ct_prepare(ct)==0 && ct->rpm_epoch==3);
    CHECK(i915n_ct_prepare(ct)==-EBUSY && ct->rpm_epoch==3);
    ct->opening=false;
    ct->rpm_epoch=(u32)-2;
    CHECK(i915n_ct_prepare(ct)<0);
    ready();
    CHECK(i915n_ct_prepare(ct)<0);
    intel_guc_ct_event_handler(ct);
    ct->enabled=false;
    CHECK(i915n_ct_prepare(ct)<0 && ct->rpm_epoch==2);
    ready();
    ct->enabled=false;
    atomic_set(&ct->requests.dispatching,1);
    CHECK(i915n_ct_prepare(ct)<0);
#endif
    host_printf("PASS RX, worker, IRQ and generation cases\n");
    return 0;
}
