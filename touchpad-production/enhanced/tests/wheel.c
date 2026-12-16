/* streamio.c:6361..6430 overlays copyresp on copyreq. Test that exact ABI. */
static void respond(mblk_t *m,int cmd,void *arg,size_t size,int error){
    struct copyreq *rq=(void*)m->data;
    assert(rq->cq_cmd==cmd&&rq->cq_size==size&&(void*)rq->cq_addr==arg);
    if(m->type==M_COPYIN){
        assert(!m->b_cont);
        if(!error){
            m->b_cont=allocb(size,0);
            memcpy(m->b_cont->data,arg,size);m->b_cont->b_wptr+=size;
        }
    }else{
        assert(m->type==M_COPYOUT&&MBLKL(m->b_cont)==size);
        if(!error)memcpy(arg,m->b_cont->data,size);
        freemsg(m->b_cont);m->b_cont=NULL;
    }
    m->type=M_IOCDATA;
    struct copyresp *r=(void*)m->data;
    r->cp_rval=(char*)(uintptr_t)error;r->cp_flag=0;
    m->b_wptr=m->b_rptr+sizeof *r;
    if(error){tp_iichid_stream_wput(pair+1,m);assert(!answer&&!live);}
}
static int ioctl(int fd,int cmd,void *arg){
    assert(fd==99);
    size_t sz=cmd==VUIDGWHEELCOUNT?sizeof(int):sizeof(wheel_state);
    mblk_t *m=request(cmd,TRANSPARENT,&arg,sizeof arg);
    if(cmd!=VUIDGWHEELCOUNT)respond(call(m,M_COPYIN),cmd,arg,sz,0);
    if(cmd!=VUIDSWHEELSTATE)respond(call(m,M_COPYOUT),cmd,arg,sz,0);
    check(m,0,0);
    return 0;
}
static void testwheel(void){
    dev_t dev=0;
    assert(!tp_iichid_stream_open(pair,&dev,0,0,NULL));
    depth=0;
    int count=0;
    ioctl(99,VUIDGWHEELCOUNT,&count);assert(count==1);
    wheel_info wi={1,0,-1};
    ioctl(99,VUIDGWHEELINFO,&wi);assert(wi.format==VUID_WHEEL_FORMAT_VERTICAL);
    wheel_state w={1,0,~0U};
    ioctl(99,VUIDGWHEELSTATE,&w);assert(w.stateflags==1);
    for(int cmd=VUIDGWHEELINFO;cmd<=VUIDSWHEELSTATE;cmd++){
        check(request(cmd,4,&w,4),EINVAL,0);
        wheel_state bad={1,1,1};
        check(request(cmd,12,&bad,12),EINVAL,0);
        bad.id=0;bad.vers=0;
        check(request(cmd,12,&bad,12),EINVAL,0);
        void *a=&w;
        mblk_t *m=call(request(cmd,TRANSPARENT,&a,sizeof a),M_COPYIN);
        respond(m,cmd,a,12,EFAULT);
        if(cmd!=VUIDSWHEELSTATE){
            m=call(request(cmd,12,&w,12),M_IOCACK);
            assert(*(int*)(m->b_cont->data+8)==(cmd==VUIDGWHEELINFO?2:1));freemsg(m);
            m=request(cmd,12,&w,12);budget=0;check(m,ENOSR,0);budget=-1;
            m=call(request(cmd,TRANSPARENT,&a,sizeof a),M_COPYIN);
            respond(m,cmd,a,12,0);respond(call(m,M_COPYOUT),cmd,a,12,EFAULT);
        }
    }
    w.stateflags=3;check(request(VUIDSWHEELSTATE,12,&w,12),EINVAL,0);
    w.stateflags=0;check(request(VUIDSWHEELSTATE,12,&w,12),0,0);
    ioctl(99,VUIDGWHEELSTATE,&w);assert(w.stateflags==0);
    tp_pointer_event_t wheel={.type=TP_POINTER_EVENT_WHEEL,.value=-3};
    state.ti_seen_epoch=state.ti_wheel_epoch;
    tp_iichid_publish_events(slot,&wheel,1);assert(!depth);
    w.stateflags=1;ioctl(99,VUIDSWHEELSTATE,&w);
    tp_iichid_publish_events(slot,&wheel,1);assert(!depth);
    state.ti_seen_epoch=state.ti_wheel_epoch;
    budget=0;tp_iichid_publish_events(slot,&wheel,1);assert(!depth);budget=-1;
    Firm_event b;
    for(int i=-256;i<=256;i++)
        assert((tp_vuid_map_event(TP_VUID_WHEEL,i,&b)==0)==(i&&abs(i)<=3));
    int start=wheels;
    for(int i=0;i<1000000;i++)tp_iichid_publish_events(slot,&wheel,1);
    assert(depth==48&&wheels==start+3&&!live);
    for(int i=0;i<500000;i++){
        if(!(i%11))depth-=16;
        tp_iichid_publish_events(slot,&wheel,1);
    }
    assert(depth==48&&wheels==start+3+45455&&!live);
    motion(1,2);assert(!held);depth=32;motion(1,2);assert(held&&depth==48);
    depth=0;tp_iichid_publish_events(slot,&wheel,1);assert(!depth);
    budget=0;motion(0,0);assert(!held&&depth==16);budget=-1;
    w.stateflags=0;ioctl(99,VUIDSWHEELSTATE,&w);
    tp_iichid_stream_close(pair,0,NULL);
    assert(!tp_iichid_stream_open(pair,&dev,0,0,NULL)&&state.ti_wheel_flags==1);
    tp_iichid_stream_close(pair,0,NULL);assert(!live);
    puts("PASS wheel ABI, copy failures, inline, enable, pressure 1M + 500k, drag priority, UP, reopen");
}
