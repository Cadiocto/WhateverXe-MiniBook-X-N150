/* SPDX-License-Identifier: MIT
 * Include only in the post-patch RAM fixture. Both descriptors name the
 * same file description. Decode the transport through the actual client. */
#include "receive.h"
static int reader(void *arg, struct n150_receipt *io)
{
    struct vgt_reply out={0};
    _Static_assert(sizeof out.payload==sizeof *io,"receipt size");
    memcpy(out.payload,io,sizeof *io);
    int err=vgatext_npe_session(VGT_READ,&lease,*(int *)arg,NULL,&out);
    if (err) {
        assert(!memcmp(&out,&(struct vgt_reply){0},sizeof out));
        return err;
    }
    assert(!out.receipt && !out.operation && out.generation==7);
    assert(out.cleanup==(publish==2 ? EIO : 0));
    memcpy(io,out.payload,sizeof *io);
    return 0;
}
static pthread_barrier_t readers;
static void *read_once(void *arg)
{
    struct n150_receipt io;
    pthread_barrier_wait(&readers);
    int error;
    do {
        error=n150_receive(&accepted,reader,arg,&io);
        if (error==EAGAIN) sched_yield();
    } while (error==EAGAIN);
    if (error) {
        assert(error==EPERM && !memcmp(&io,&(struct n150_receipt){0},sizeof io));
    } else {
        assert(io.first_cleanup==EBUSY && !io.stop_error && !io.primary);
        assert(io.release_error==(publish==2 ? EIO : 0));
        assert(!!io.frame.stop.flags==(publish==1));
    }
    *(int *)arg=!error;
    return NULL;
}
static void *pause_reply(void *arg)
{
    struct vgt_reply *reply=arg;
    assert(vgatext_npe_session(VGT_READ,&lease,4,NULL,reply)==EPERM);
    assert(!memcmp(reply,&(struct vgt_reply){0},sizeof *reply));
    return NULL;
}
static int close_session(void)
{
    return vgatext_npe_session(VGT_CLOSE,&lease,-1,NULL,NULL);
}
static void check_session_races(void)
{
    compete(4);
    compete(5);
    pthread_t a,b;
    int pairs=gets;
    assert(!pthread_barrier_init(&readers,NULL,2));
    for (unsigned i=0;i<256;i++) {
        reset();
        publish=1+(i&1);
        assert(!start(3));
        run(NULL);
        run(NULL);
        assert(stopped==1 && vgt_phase==VGS_READY);
        int left=3,right=4;
        assert(!pthread_create(&a,NULL,read_once,&left));
        assert(!pthread_create(&b,NULL,read_once,&right));
        assert(!pthread_join(a,NULL) && !pthread_join(b,NULL));
        assert(left+right==1 && vgt_phase==VGS_READ && gets==releases);
        assert(close_session()==EPERM && stopped==1);
    }
    assert(!pthread_barrier_destroy(&readers));
    assert(gets-pairs>=3*256);
    puts("256 session races with dup, exactly one receipt, 128 IDLE losses without STOP flags.");
    for (unsigned mode=0;mode<4;mode++) {
        reset();
        arrived=release=hold=0;
        struct vgt_reply reply={0};
        assert(!start(3));
        if (!mode) {
            publish=0;
            hold=N150_OPEN;
            assert(!pthread_create(&a,NULL,run,NULL));
        } else {
            run(NULL);
            assert(vgt_phase==VGS_READY);
            memcpy(reply.payload,&accepted,sizeof accepted);
            if (mode==2) reply.payload[0]^=1;
            hold=N150_TAKE;
            assert(!pthread_create(&a,NULL,pause_reply,&reply));
        }
        while (!arrived) sched_yield();
        if (mode==3) revoked=1;
        else assert(!close_session());
        release=1;
        assert(!pthread_join(a,NULL));
        hold=0;
        assert(stopped==1 && vgt_phase==VGS_CLOSED && visiting==!!mode);
        assert(n150_phase(&stage.terminal)==((mode==1 || mode==3) ? N150_TAKEN : N150_CLOSED));
        revoked=0;
        assert(take(3,&reply)==EPERM && close_session()==EPERM);
    }
    puts("CLOSE after OPEN, accepted and denied TAKE, revocation after TAKE. No late reply or second STOP.");
    for (unsigned i=0;i<2;i++) {
        reset();
        resume=publish=0;
        assert(!start(3) && !pthread_create(&a,NULL,run,NULL));
        while (!visiting) sched_yield();
        if (i) {
            irq=1;
            timer(NULL);
            irq=0;
        } else assert(!close_session());
        assert(!vgt_live() && stage.submit_gate==3 && !stopped);
        resume=1;
        assert(!pthread_join(a,NULL));
        assert(stopped==1 && stage.state==LKPI_HELD && gets==releases);
        if (i) assert(vgt_boot.result==ETIMEDOUT && !close_session());
        assert(close_session()==EPERM);
    }
    puts("Active close and timer during visit, HELD twice, single shutdown, balanced file references.");
}
