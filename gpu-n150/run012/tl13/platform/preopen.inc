/* SPDX-License-Identifier: MIT
 * An early probe can fail before the private receipt channel even exists.
 * The two builds run the same denial, no actual device or DMA involved. */
static void fail_probe(int error, int cleanup, int expired)
{
    reset();
    probe_errno=error;
    probe_cleanup=cleanup;
    probe_timeout=expired;
    assert(!start(3));
    run(NULL);
    assert(vgt_boot.report.operation==error && vgt_boot.report.cleanup==cleanup);
    assert(!vgt_owner.watching && !visiting && !stopped && !stage.submit_gate);
    assert(!n150_phase(&stage.terminal));
    assert(gets==releases);
}

#ifndef TEST_rejected
static void *read_denial(void *arg)
{
    int fd=*(int *)arg, error;
    if (!pause_match)
        pthread_barrier_wait(&readers);
    struct n150_receipt io;
    do {
        error=n150_receive(&accepted,reader,&fd,&io);
        if (error==EAGAIN)
            sched_yield();
    } while (error==EAGAIN);
    assert((error==ENODEV || error==EPERM) &&
        !memcmp(&io,&(struct n150_receipt){0},sizeof io));
    *(int *)arg=error;
    return NULL;
}
#endif

static void check_preopen(void)
{
    struct vgt_reply reply;
    fail_probe(ENODEV,0,0);
#ifdef TEST_rejected
    assert(vgt_phase==VGS_READY && take(3,&reply)==EIO && take(4,&reply)==EIO);
    assert(vgt_phase==VGS_READY && !close_session());
    puts("BEFORE: probe ENODEV, two READs returned EIO and left READY without OPEN.");
#else
    assert(vgt_phase==VGS_PREOPEN);
    curproc=&child;
    assert(take(3,&reply)==EPERM);
    curproc=&client;
    assert(take(5,&reply)==EPERM);
    lease.serial++;
    assert(take(3,&reply)==EPERM);
    lease.serial--;
    assert(vgt_phase==VGS_PREOPEN && take(4,&reply)==ENODEV && vgt_phase==VGS_READ);
    assert(take(3,&reply)==EPERM && close_session()==EPERM && !stopped);
    puts("AFTER: original open only, ENODEV once, second READ denied. Reply empty.");

    for (unsigned i=0;i<2;++i) {
        fail_probe(ENOMEM, i ? EBUSY : EIO, 0);
        assert(take(3,&reply)==ENOMEM && vgt_phase==VGS_HELD);
        assert(take(4,&reply)==EPERM && close_session()==EPERM);
        assert(stage.state==LKPI_HELD && discard_count==(int)i && !stopped);
    }
    for (unsigned i=0;i<5;++i) {
        fail_probe(ENODEV,0,i==3);
        if (i==0) revoked=1;
        if (i==1) assert(!close_session());
        if (i==2) fake_now=request.deadline;
        if (i==3) assert(vgt_boot.report.expired && vgt_owner.expired);
        if (i==4) vgt_boot.report.generation=0;
        assert(take(3,&reply)==EPERM && vgt_phase==VGS_CLOSED);
        revoked=0;
        assert(take(4,&reply)==EPERM && !vgt_owner.watching && !stopped);
    }
    puts("Uncertain cleanup HELD twice. Revocation, CLOSE, deadline, timer and wrong epoch denied.");
    for (unsigned i=0;i<3;++i) {
        fail_probe(ENODEV,0,0);
        if (i==0) vgt_boot.report.operation=vgt_boot.result=0;
        if (i==1) vgt_boot.report.operation=vgt_boot.result=4096;
        if (i==2) vgt_boot.result=ENOMEM;
        assert(take(3,&reply)==EIO && vgt_phase==VGS_HELD);
        assert(take(4,&reply)==EPERM && !vgt_owner.watching && !stopped);
    }
    puts("Missing, out-of-range and conflicting errno held, zero payload.");

    pthread_t left,right;
    assert(!pthread_barrier_init(&readers,NULL,2));
    for (unsigned i=0;i<128;++i) {
        fail_probe(ENODEV,0,0);
        int a=3,b=4;
        assert(!pthread_create(&left,NULL,read_denial,&a));
        assert(!pthread_create(&right,NULL,read_denial,&b));
        assert(!pthread_join(left,NULL) && !pthread_join(right,NULL));
        assert((a==ENODEV && b==EPERM) || (a==EPERM && b==ENODEV));
        assert(vgt_phase==VGS_READ && gets==releases && !n150_phase(&stage.terminal));
    }
    assert(!pthread_barrier_destroy(&readers));
    for (unsigned i=0;i<3;++i) {
        fail_probe(ENODEV,0,0);
        int fd=4;
        pause_match=1;
        assert(!pthread_create(&left,NULL,read_denial,&fd));
        while (!matching) sched_yield();
        assert(vgt_phase==VGS_READING);
        if (i==0) assert(!close_session());
        if (i==1) revoked=1;
        if (i==2) fake_now=request.deadline;
        continue_match=1;
        assert(!pthread_join(left,NULL) && fd==EPERM);
        assert(vgt_phase==VGS_CLOSED && gets==releases && !n150_phase(&stage.terminal));
    }
    puts("128 pre-OPEN reader races. CLOSE, revocation and deadline during READ. No receipt.");
#endif
}
