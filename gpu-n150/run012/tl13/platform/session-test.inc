/* SPDX-License-Identifier: MIT */
#include <stdlib.h>
static ddi_taskq_t q;
static int witness(void) { abort(); }
static int fabric(void) { abort(); }
static struct vgt_request request;
static void setup(void)
{
    init();
    memset(&vgt_boot,0,sizeof vgt_boot);
    vgt_phase=VGS_NEW;
    resume=publish=1;
    visiting=stopped=reject_queue=0;
    queued=NULL;
    accepted=(struct n150_check3_frame){
        .version=N150_C3_VERSION,.bytes=sizeof accepted,.op=N150_C3_BEGIN,
        .ctx_id=3,.id={1,2,3,4},
        .grant={.owner=8,.context=9,.generation=7,.flags=N150_C3_GRANT_OK}
    };
    request=(struct vgt_request){&q,&dev,&panel,3,
        {vgt_begin,vgt_valid,vgt_arm,vgt_verify,vgt_observe_job},
        visit,&sc,data,3072,2000000};
    panel=(npe_panel_t){NULL,witness,{{&dev,witness},{&sc,fabric}}};
    assert(!signal_owner(1,55));
    /* Reset the independent transport used by the worker. */
    memset(&stage.terminal,0,sizeof stage.terminal);
}
#ifdef TEST_prior
int main(void)
{
    setup();
    assert(!vgatext_npe_service(VGT_START,&other,&child,55,&request,NULL));
    assert(queued && !visiting && !stopped && original==0 && client==0);
    puts("PRIOR raw kernel START queues a request with two opaque identifiers, no file table check.");
}
#else
static _Atomic int revoked, pause_match, matching, continue_match;
static int linked, unlink_on_valid, valid_calls;
static int context, actual;
static _Bool matches(const file_t *fp, const void *process, uint64_t serial,
    dev_info_t *dip, uint64_t generation, struct drm_file *file, struct i915_gem_context *ctx)
{
    if (pause_match) {
        matching=1;
        while (!continue_match) sched_yield();
    }
    return !revoked && fp==&original && process==&client && serial==55 && dip==&dev &&
        (!generation || generation==7) && (!file || (linked && (void *)file==&actual)) &&
        (!ctx || (void *)ctx==&context);
}
static struct vgt_client lease;
static void reset(void)
{
    setup();
    assert(gets==releases);
    vgt_enrolled=0;
    curproc=&client;
    revoked=pause_match=matching=continue_match=0;
    linked=1;
    unlink_on_valid=valid_calls=0;
    fake_now=1000;
    probe_errno=probe_cleanup=probe_timeout=discard_count=0;
    lease=(struct vgt_client){ &original,&client,55,&dev,matches };
}
static int start(int fd)
{
    int error=vgatext_npe_session(VGT_START,&lease,fd,&request,NULL);
    assert(gets==releases);
    return error;
}
static int take(int fd, struct vgt_reply *reply)
{
    *reply=(struct vgt_reply){0};
    memcpy(reply->payload,&accepted,sizeof accepted);
    int err=vgatext_npe_session(VGT_READ,&lease,fd,NULL,reply);
    if (err) assert(!memcmp(reply,&(struct vgt_reply){0},sizeof *reply));
    assert(gets==releases);
    return err;
}
static void *run(void *arg)
{
    assert(!arg && queued);
    queued(job_arg);
    return NULL;
}
static int begin(struct drm_file *f, struct i915_gem_context *ctx,
    const uint32_t *id, struct console_grant *g)
{
    assert((void *)f==&actual && (void *)ctx==&context && id && g);
    g->generation=7;
    return 0;
}
/* The provider can finish other work while checking a grant. A file can
 * cease to match while the original opening and generation remain live. */
static _Bool validate(struct drm_file *file, const struct console_grant *g)
{
    assert((void *)file==&actual && g->generation==7 && linked);
    valid_calls++;
    if (unlink_on_valid) linked=0;
    return 1;
}
#include "session-races.inc"
#include "preopen.inc"
int main(void)
{
    struct vgt_reply reply;
#ifdef TEST_rejected
    check_preopen();
    return 0;
#endif
    reset();
    assert(vgatext_npe_service(VGT_START,&other,&child,55,&request,NULL)==EPERM && !queued);
    assert(start(-1) && start(6) && start(5) && !queued);
    curproc=&child;
    assert(start(3) && !queued);
    curproc=&client;
    for (int i=0;i<13;i++) {
        reset();
        switch (i) {
        case 0: lease.serial++; break;
        case 1: lease.matches=NULL; break;
        case 2: lease.file=&other; break;
        case 3: revoked=1; break;
        case 4: sc.devi=NULL; break;
        case 5: sc.npe_stage=NULL; break;
        case 6: sc.npe_panel=&panel; break;
        case 7: sc.npe_busy=1; break;
        case 8: panel.display.engine.cookie=&sc; break;
        case 9: panel.display.engine.read=fabric; break;
        case 10: panel.display.fabric.read=NULL; break;
        case 11: panel.observe=NULL; break;
        case 12: request.pipe=4; break;
        }
        assert(start(3) && !queued && !vgt_owner.taken);
    }
    reset();
    reject_queue=1;
    assert(start(3)==EIO && !queued && start(3)==EBUSY);
    reset();
    assert(!start(3) && start(3)==EBUSY && take(4,&reply)==EAGAIN);
    revoked=1;
    run(NULL);
    assert(!vgt_owner.taken && !visiting && !stopped && take(4,&reply)==EPERM);
    reset();
    assert(!start(3));
    assert(!vgatext_npe_session(VGT_CLOSE,&lease,-1,NULL,NULL));
    run(NULL);
    assert(!vgt_owner.taken && !visiting && !stopped);
    reset();
    assert(!start(4));
    run(NULL);
    assert(stopped==1 && visiting==1 && vgt_phase==VGS_READY);
    curproc=&child;
    assert(take(3,&reply)==EPERM);
    curproc=&client;
    assert(take(5,&reply)==EPERM);
    lease.serial++;
    assert(take(3,&reply)==EPERM);
    lease.serial--;
    assert(!take(3,&reply) && reply.generation==7 && !reply.cleanup);
    assert(take(4,&reply)==EPERM && stopped==1);
    reset();
    resume=0;
    publish=0;
    request.ops.begin=begin;
    request.ops.valid=validate;
    assert(!start(3));
    pthread_t tid;
    assert(!pthread_create(&tid,NULL,run,NULL));
    while (!visiting) sched_yield();
    struct console_grant g={0};
    uint32_t id[4]={1};
    assert(!vgt_current(8,NULL,NULL));
    assert(vgt_begin((void *)&other,(void *)&context,id,&g)==-EPERM);
    assert(vgt_begin((void *)&actual,(void *)&other,id,&g)==-EPERM);
    assert(!vgt_begin((void *)&actual,(void *)&context,id,&g) && g.generation==7);
    assert(!vgt_callbacks.valid((void *)&other,&g) && valid_calls==0);
    assert(vgt_callbacks.valid((void *)&actual,&g) && valid_calls==1);
    unlink_on_valid=1;
    assert(!vgt_callbacks.valid((void *)&actual,&g));
    assert(!linked && valid_calls==2 && vgt_live());
    assert(!vgt_callbacks.valid((void *)&actual,&g) && valid_calls==2);
    puts("DRM file unlinked during provider.valid, stale grant refused with live opening and epoch.");
    revoked=1;
    assert(!vgt_live() && stage.submit_gate==3);
    assert(!vgatext_npe_session(VGT_CLOSE,&lease,-1,NULL,NULL));
    resume=1;
    assert(!pthread_join(tid,NULL));
    assert(stopped==1 && stage.state==LKPI_HELD && take(3,&reply)==EPERM);
    printf("FIXED process, file, dup, reopen, serial, epoch, DRM file and context. %d getf/releasef pairs.\n",gets);
    puts("13 source refusals, queue failure, close before work, revocation during visit, one TAKE, uncertain shutdown HELD.");
    check_session_races();
    check_preopen();
    puts("RAM provider and file table only. No platform issuer, hardware or DMA exercised.");
}
#endif
