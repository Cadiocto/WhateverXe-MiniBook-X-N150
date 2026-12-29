/* SPDX-License-Identifier: MIT
 * Compiles the owner and LinuxKPI transport directly from the patches.
 * The scheduler, timer, device and GT are RAM fixtures. No DMA.
 */
#include <stdint.h>
#include <stddef.h>
#include <errno.h>
#include <string.h>
#include <stdio.h>
#include <pthread.h>
#include <assert.h>
#include <stdatomic.h>
#include "receipt.h"

typedef unsigned uint_t;
typedef long hrtime_t;
typedef int boolean_t;
typedef int timeout_id_t;
typedef struct dev_info dev_info_t;
typedef struct {
    uint64_t nr_gen, nr_did, nr_buffer_gen, nr_idle_gen, nr_idle_serial;
    uint64_t nr_qi_gen, nr_drain_gen, nr_drain_serial;
    struct { dev_info_t *dip; uint64_t generation; } nr_token;
    const void *nr_grant, *nr_domain;
    unsigned nr_stage, nr_thread, nr_buffer;
} npe_retire_t;
struct dev_info { struct { npe_retire_t na_retire; } devi_npe_audit; };
typedef struct { int unused; } npe_panel_t;
struct lkpi_pdev {
    struct lkpi_npe_stage *lp_stage;
    int lp_removed, lp_busy_thread, lp_cmd_thread, lp_pdev;
    uint64_t lp_idle_done, lp_drain_done;
};
struct lkpi_npe_stage {
    struct n150_channel terminal;
    struct lkpi_pdev *lp;
    struct { dev_info_t *dip; } pending;
    const void *console;
    unsigned submit_gate, state, visited, removing, reported, remove_error, bus;
    unsigned timer_expired;
    uint64_t gen;
};
struct vgatext_softc {
    struct lkpi_npe_stage *npe_stage;
    npe_panel_t *npe_panel;
    unsigned npe_busy;
};
enum { B_FALSE, VGT_FROZEN, LKPI_ACTIVE, LKPI_SPENT, LKPI_HELD };
static struct lkpi_npe_stage stage;
static struct lkpi_pdev lp;
static struct vgatext_softc sc;
static dev_info_t dev;
static npe_panel_t panel;
static _Thread_local int irq;
#define DEVI(d) (d)
#define servicing_interrupt() irq
#define ddi_get_driver_private(dip) (&sc)
#define lkpi_npe_bound(s,p) ((s)->lp == (p))
#define lkpi_pci_io_closed(d) (*(d) == 1)
#define i_ddi_npe_quarantined(dip) 0
#define ddi_get_instance(dip) 0
#define getsoftc(i) (&sc)
#ifdef TEST_session
static _Atomic hrtime_t fake_now;
static int probe_errno, probe_cleanup, probe_timeout, discard_count;
#define gethrtime() (fake_now)
#else
#define gethrtime() 1000
#endif
#define delay(t) ((void)0)
#define drv_usectohz(t) (t)
#define membar_enter() __atomic_thread_fence(__ATOMIC_ACQUIRE)
#define membar_exit() __atomic_thread_fence(__ATOMIC_RELEASE)
#define atomic_swap_uint(p,v) __atomic_exchange_n(p,v,__ATOMIC_SEQ_CST)
#define atomic_cas_uint(p,o,n) __sync_val_compare_and_swap(p,o,n)
static void (*timer)(void *);
static int timeout(void (*f)(void *), void *a, long ticks)
{
    assert(f && !a && ticks > 0);
    timer = f;
    return 1;
}
static int untimeout(int n) { assert(n == 1); timer = NULL; return 0; }
static int vgatext_npe_transfer(dev_info_t *d, npe_panel_t *p, unsigned pipe,
    struct lkpi_npe_stage **s)
{
    assert(d == &dev && p == &panel && pipe == 3);
    *s = &stage;
    return 0;
}
#define n150_c3_grant console_grant
typedef int ddi_taskq_t;
#define DDI_NOSLEEP 1
#define DDI_SUCCESS 0
static void (*queued)(void *);
static void *job_arg;
static int reject_queue;
static int __attribute__((unused))
ddi_taskq_dispatch(ddi_taskq_t *q, void (*run)(void *), void *arg, uint_t flags)
{
    assert(q && run && arg && flags == DDI_NOSLEEP && !queued);
    if (reject_queue) return -1;
    queued = run;
    job_arg = arg;
    return DDI_SUCCESS;
}
#ifndef PRIOR
#define lkpi_npe_receipt_v1 interpose_receipt
#endif
#include "owner.inc"
#undef lkpi_npe_receipt_v1
#undef n150_c3_grant
int
#include "route.inc"
#ifndef PRIOR
static _Atomic unsigned hold, arrived, release;
int interpose_receipt(struct lkpi_npe_stage *s, const void *c, unsigned op,
    uint64_t serial, void *io, size_t n)
{
    int error=lkpi_npe_receipt_v1(s,c,op,serial,io,n);
    if (hold==op) {
        arrived=1;
        while (!release) sched_yield();
    }
    return error;
}
#endif

static void init(void)
{
    npe_retire_t *r = &dev.devi_npe_audit.na_retire;
    stage = (struct lkpi_npe_stage){
        .console=&sc, .lp=&lp, .pending={ &dev }, .gen=7, .state=LKPI_ACTIVE
    };
    lp = (struct lkpi_pdev){ .lp_stage=&stage };
    sc = (struct vgatext_softc){ &stage, &panel, VGT_FROZEN };
    *r = (npe_retire_t){ .nr_gen=7, .nr_grant=&r->nr_token,
        .nr_token={ &dev, 7 }, .nr_domain=&lp, .nr_did=4 };
    memset(&vgt_owner, 0, sizeof vgt_owner);
}
static int signal_owner(unsigned op, uint64_t serial)
{
    return lkpi_npe_receipt_v1(&stage, &sc, op, serial, NULL, 0);
}
static _Atomic int visiting, resume, stopped;
static uint32_t data[3072];
int lkpi_npe_data_alloc(struct lkpi_npe_stage *s, uint32_t *p, size_t n)
{ assert(s == &stage && p == data && n == 3072); return 0; }
int lkpi_npe_data_discard(struct lkpi_npe_stage *s, uint32_t *p, size_t n)
{
#ifdef TEST_session
    discard_count++;
    if (s->state == LKPI_HELD)
        return EBUSY;
#endif
    return lkpi_npe_data_alloc(s,p,n);
}
int lkpi_npe_probe_check3(struct lkpi_npe_stage *s, dev_info_t *d,
    const void *c, const struct i915n_check3_owner *o, uint32_t *p, size_t n, int *rc)
{
    assert(d == &dev && c == &sc && o == &vgt_callbacks && rc);
#ifdef TEST_session
    if (probe_errno) {
        *rc=probe_cleanup;
        s->state=probe_cleanup ? LKPI_HELD : LKPI_SPENT;
        if (probe_timeout) {
            irq=1;
            timer(NULL);
            irq=0;
        }
        return probe_errno;
    }
#endif
    return lkpi_npe_data_alloc(s,p,n);
}
int lkpi_npe_submit(struct lkpi_npe_stage *s, dev_info_t *d, vgt_visit_t visit, void *arg)
{
    assert(s == &stage && d == &dev);
    assert(!atomic_cas_uint(&s->submit_gate, 0, 1));
    return visit(arg,(void *)s,0x5000,12288);
}
#ifndef PRIOR
static int publish;
static struct n150_check3_frame accepted;
#endif
int lkpi_npe_shutdown(struct lkpi_npe_stage *s, dev_info_t *d, uint32_t *p, size_t n)
{
    assert(!stopped++ && d == &dev && s == &stage && p == data && n == 3072);
#ifndef PRIOR
    if (publish) {
        npe_retire_t *r=&d->devi_npe_audit.na_retire;
        r->nr_stage=5;
        r->nr_buffer_gen=r->nr_idle_gen=r->nr_qi_gen=r->nr_drain_gen=7;
        r->nr_idle_serial=publish==2 ? 0 : 1;
        r->nr_drain_serial=2;
        struct n150_check3_frame m=accepted;
        m.stop.flags=N150_C3_STOP_OK;
        m.stop.idle_generation=m.stop.drain_generation=7;
        assert(!n150_snapshot(&s->terminal,7,&m,0,-EBUSY,0));
        s->state=LKPI_SPENT;
        s->reported=lp.lp_removed=lp.lp_pdev=1;
        lp.lp_idle_done=lp.lp_drain_done=7;
        return 0;
    }
#endif
    s->state=LKPI_HELD;
    lp.lp_removed=1;
    return EIO;
}
static int visit(void *arg, struct dma_resv *r, uint64_t bus, size_t n)
{
    assert(arg == &sc && r == (void *)&stage && bus == 0x5000 && n == 12288);
    visiting = 1;
    while (!resume) sched_yield();
    return 0;
}
static void *worker(void *arg)
{
    const struct i915n_check3_owner ops = {
        vgt_begin, vgt_valid, vgt_arm, vgt_verify, vgt_observe_job
    };
    struct vgt_check3_result *out = arg;
    int rc = vgatext_npe_check3(&dev,&panel,3,&ops,visit,&sc,data,3072,55,2000000,out);
    assert(rc != 0 && out->cleanup && out->receipt);
    return NULL;
}
static void stall(int expired)
{
    pthread_t tid;
    struct vgt_check3_result report;
    init();
    resume = visiting = stopped = 0;
    assert(!pthread_create(&tid,NULL,worker,&report));
    while (!visiting) sched_yield();
    assert(signal_owner(4,56) == EPERM && stage.submit_gate == 1);
    if (expired) {
        irq=1;
        timer(NULL);
        irq=0;
    } else {
        assert(!signal_owner(4,55));
    }
    unsigned gate = __atomic_load_n(&stage.submit_gate, __ATOMIC_ACQUIRE);
    int open = vgt_live();
    assert(!stopped && stage.state == LKPI_ACTIVE);
    resume=1;
    assert(!pthread_join(tid,NULL));
    printf("stalled %s: gate=%u live=%d operation=%d shutdown=%d held=%d\n",
        expired?"timeout":"disconnect",gate,open,report.operation,stopped,
        stage.state == LKPI_HELD);
    assert(stopped==1 && stage.state==LKPI_HELD);
#ifdef PRIOR
    assert(gate == 1 && open == !expired);
#else
    assert(gate == 3 && !open && report.operation);
#endif
}
#ifndef PRIOR
#include "worker.inc"
/* Compete with the exact submit_gate transition used in lkpi_npe_gem_visit.
 * If CAS wins, the owner loses liveness before returning to the visitor.
 * If revocation wins, no visitor can start. Neither event authorizes free. */
static pthread_barrier_t race;
static void *close_gate(void *arg)
{
    unsigned op=*(unsigned *)arg;
    for (unsigned i=0; i<512; i++) {
        pthread_barrier_wait(&race);
        irq=(op==5);
        assert(signal_owner(op,55)==0);
        pthread_barrier_wait(&race);
    }
    return NULL;
}
static void compete(unsigned op)
{
    pthread_t tid;
    assert(!pthread_barrier_init(&race,NULL,2));
    assert(!pthread_create(&tid,NULL,close_gate,&op));
    for (unsigned i=0; i<512; i++) {
        init();
        assert(!signal_owner(1,55));
        assert(signal_owner(op,54)==EPERM && !stage.submit_gate);
        assert(!signal_owner(6,55));
        pthread_barrier_wait(&race);
        unsigned old=atomic_cas_uint(&stage.submit_gate,0,1);
        pthread_barrier_wait(&race);
        assert((old==0 && stage.submit_gate==3) ||
            (old==2 && stage.submit_gate==2));
        assert(signal_owner(6,55) && atomic_cas_uint(&stage.submit_gate,0,1));
        assert(stage.state==LKPI_ACTIVE && !lp.lp_removed);
        assert(n150_phase(&stage.terminal)==(op==5 ? N150_WAIT : N150_CLOSED));
    }
    assert(!pthread_join(tid,NULL));
    assert(!pthread_barrier_destroy(&race));
    printf("512 races against %s, no replay or release\n",
        op==5 ? "timer" : "close");
}
#endif
int main(void)
{
    stall(0);
    stall(1);
#ifndef PRIOR
    compete(4);
    compete(5);
    check_worker();
#endif
    return 0;
}
