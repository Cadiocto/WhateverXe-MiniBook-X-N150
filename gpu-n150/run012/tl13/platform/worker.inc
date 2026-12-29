/* SPDX-License-Identifier: MIT
 * Boot, interrupts, DMA and DDI scheduling are fixtures.
 */
#include "receive.h"
static int opening, process;
static ddi_taskq_t queue;
static int service(unsigned op, const struct vgt_request *q, struct vgt_reply *r)
{
    return vgatext_npe_service(op, &opening, &process, 55, q, r);
}

static int read_service(void *peer, struct n150_receipt *io)
{
    struct vgt_reply r = {0};
    _Static_assert(sizeof(r.payload) == sizeof(*io), "receipt size");
    memcpy(r.payload,io,sizeof *io);
    int err = vgatext_npe_service(VGT_READ, peer, &process, 55, NULL, &r);
    if (!err) {
        assert(!r.operation && !r.receipt && r.generation == 7);
        assert(r.cleanup == (publish == 2 ? EIO : 0));
        memcpy(io,r.payload,sizeof *io);
    }
    return err;
}

static void *read_worker(void *arg)
{
    struct n150_receipt io;
    int err;
    do {
        err = n150_receive(&accepted, read_service, &opening, &io);
        if (err==EAGAIN) sched_yield();
    } while (err==EAGAIN);
    if (err) assert(err == EPERM && !io.frame.stop.flags);
    else {
        assert(io.first_cleanup == EBUSY && !io.stop_error && !io.primary);
        assert(io.release_error == (publish == 2 ? EIO : 0));
        assert(!!io.frame.stop.flags == (publish == 1));
    }
    *(int *)arg = !err;
    return NULL;
}
static void *run_worker(void *arg)
{
    assert(!arg);
    queued(job_arg);
    return NULL;
}
static void reset_service(void)
{
    init();
    memset(&vgt_boot, 0, sizeof vgt_boot);
    vgt_phase = VGS_NEW;
    queued = NULL;
    stopped = visiting = resume = reject_queue = publish = 0;
    accepted = (struct n150_check3_frame){
        .version=N150_C3_VERSION, .bytes=sizeof accepted, .op=N150_C3_BEGIN,
        .ctx_id=3, .id={1,2,3,4},
        .grant={.owner=8, .context=9, .generation=7, .flags=N150_C3_GRANT_OK}
    };
}
#include "close.inc"
static void check_worker(void)
{
    struct vgt_request req = {
        &queue, &dev, &panel, 3,
        {vgt_begin, vgt_valid, vgt_arm, vgt_verify, vgt_observe_job},
        visit, &sc, data, 3072, 2000000
    };
    struct vgt_reply r = {0};
    pthread_t tid, a, b;
    const struct vgt_reply empty = {0};
    reset_service();
    memset(&r,0x55,sizeof r);
    assert(service(VGT_READ,NULL,&r)==EPERM);
    assert(!memcmp(&r,&empty,sizeof r));
    assert(vgatext_npe_service(VGT_START,NULL,&process,55,&req,NULL)==EPERM);
    assert(vgatext_npe_service(VGT_START,&opening,NULL,55,&req,NULL)==EPERM);
    assert(vgatext_npe_service(VGT_START,&opening,&process,0,&req,NULL)==EPERM);
    irq = 1;
    assert(service(VGT_START,&req,NULL)==EPERM);
    irq = 0;
#define BAD(field,value) do { struct vgt_request bad=req; bad.field=(value); \
    assert(service(VGT_START,&bad,NULL)==EINVAL && !queued); } while (0)
    BAD(ops.begin,NULL); BAD(ops.valid,NULL); BAD(ops.arm,NULL);
    BAD(ops.verify,NULL); BAD(ops.observe,NULL); BAD(visit,NULL);
    BAD(queue,NULL); BAD(words,NULL); BAD(count,3071); BAD(deadline,1000);
    BAD(dip,NULL); BAD(panel,NULL);
#undef BAD
    reject_queue = 1;
    assert(service(VGT_START,&req,NULL)==EIO && !queued);
    assert(service(VGT_START,&req,NULL)==EBUSY);
    reset_service();
    assert(!service(VGT_START,&req,NULL));
    memset(&r,0x55,sizeof r);
    assert(service(VGT_READ,NULL,&r)==EAGAIN);
    assert(!memcmp(&r,&empty,sizeof r));
    assert(!service(VGT_CLOSE,NULL,NULL));
    run_worker(NULL);
    assert(!stopped && !visiting && !vgt_owner.taken);
    reset_service();
    assert(!service(VGT_START,&req,NULL));
    assert(!pthread_create(&tid,NULL,run_worker,NULL));
    while (!visiting) sched_yield();
    assert(service(VGT_READ,NULL,&r)==EAGAIN);
    assert(!service(VGT_CLOSE,NULL,NULL));
    assert(!vgt_live() && stage.submit_gate==3 && !stopped);
    resume=1;
    assert(!pthread_join(tid,NULL));
    assert(stopped==1 && vgt_phase==VGS_CLOSED && stage.state==LKPI_HELD);
    assert(service(VGT_READ,NULL,&r)==EPERM);
    /* Read once, retain that receipt independently and reuse the slot. */
    reset_service();
    publish=resume=1;
    assert(!service(VGT_START,&req,NULL));
    run_worker(NULL);
    memcpy(r.payload,&accepted,sizeof accepted);
    assert(!service(VGT_READ,NULL,&r) && r.generation==7);
    const struct vgt_reply saved=r;
    assert(service(VGT_READ,NULL,&r)==EPERM);
    assert(!memcmp(&r,&empty,sizeof r) && saved.generation==7);
    for (unsigned i=0;i<256;i++) {
        reset_service();
        publish=1+(i&1);
        resume=1;
        struct vgt_request ephemeral=req;
        assert(!service(VGT_START,&ephemeral,NULL));
        memset(&ephemeral,0,sizeof ephemeral);
        assert(service(VGT_START,&req,NULL)==EBUSY);
        run_worker(NULL);
        run_worker(NULL);
        assert(stopped==1 && vgt_phase==VGS_READY);
        assert(vgatext_npe_service(VGT_READ,&sc,&process,55,NULL,&r)==EPERM);
        assert(vgatext_npe_service(VGT_READ,&opening,&sc,55,NULL,&r)==EPERM);
        assert(vgatext_npe_service(VGT_READ,&opening,&process,54,NULL,&r)==EPERM);
        struct n150_receipt io;
        accepted.id[1]++;
        assert(n150_receive(&accepted,read_service,&opening,&io)==EPERM);
        accepted.id[1]--;
        int left=0, right=0;
        assert(!pthread_create(&a,NULL,read_worker,&left));
        assert(!pthread_create(&b,NULL,read_worker,&right));
        assert(!pthread_join(a,NULL) && !pthread_join(b,NULL));
        assert(left+right==1 && vgt_phase==VGS_READ);
        assert(service(VGT_READ,NULL,&r)==EPERM);
        assert(service(VGT_CLOSE,NULL,NULL)==EPERM);
    }
    check_close(&req);
    puts("DDI worker fixture: missing providers, dispatch failure, early and active close, "
         "256 two-reader races, 128 IDLE losses. Exactly one receipt per published channel.");
}
