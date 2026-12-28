/* SPDX-License-Identifier: MIT
 * Pause one worker after LinuxKPI handles OPEN or TAKE. This gives
 * service CLOSE a deterministic interval before the next owner action.
 * The service, owner, receipt and LinuxKPI bodies are unmodified. */
static void *read_then_close(void *arg)
{
    struct vgt_reply *reply = arg;
    int err = service(VGT_READ, NULL, reply);
    assert(err == EPERM);
    return NULL;
}
static void check_close(const struct vgt_request *req)
{
    const struct vgt_reply empty = {0};
    for (unsigned mode=0; mode<3; mode++) {
        struct vgt_reply r={0};
        pthread_t tid;
        reset_service();
        resume=1;
        hold=arrived=release=0;
        assert(!service(VGT_START,req,NULL));
        if (mode==0) {
            hold=N150_OPEN;
            assert(!pthread_create(&tid,NULL,run_worker,NULL));
        } else {
            publish=1;
            run_worker(NULL);
            assert(vgt_phase==VGS_READY);
            memcpy(r.payload,&accepted,sizeof accepted);
            if (mode==2) r.payload[0]^=1;
            hold=N150_TAKE;
            assert(!pthread_create(&tid,NULL,read_then_close,&r));
        }
        while (!arrived) sched_yield();
        assert(vgatext_npe_service(VGT_CLOSE,&sc,&process,55,NULL,NULL)==EPERM);
        int error=service(VGT_CLOSE,NULL,NULL);
        assert(service(VGT_READ,NULL,&(struct vgt_reply){0})==EPERM);
        release=1;
        assert(!pthread_join(tid,NULL));
        hold=0;
        unsigned phase=n150_phase(&stage.terminal);
        int cleared=!memcmp(&r,&empty,sizeof r);
        printf("CLOSE after %s rc=%d closed=%d taken=%d cleared=%d\n",
            mode==0?"OPEN":mode==1?"TAKE":"denied TAKE",error,
            phase==N150_CLOSED,phase==N150_TAKEN,cleared);
        assert(!visiting == (mode==0) && stopped==1 && vgt_phase==VGS_CLOSED);
        assert(service(VGT_CLOSE,NULL,NULL)==EPERM);
        assert(service(VGT_READ,NULL,&r)==EPERM);
#ifdef BEFORE_CLOSE
        assert(error==(mode==1?EIO:0));
        assert(phase==(mode==0?N150_WAIT:mode==1?N150_TAKEN:N150_CLOSED));
        assert(cleared==(mode!=2));
#else
        assert(!error && cleared);
        assert(phase==(mode==1?N150_TAKEN:N150_CLOSED));
#endif
    }
}
