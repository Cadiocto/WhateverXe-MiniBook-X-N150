static mblk_t *request(int cmd,size_t n,void *v,size_t len) {
    mblk_t *m=allocb(128,0);m->type=M_IOCTL;
    struct iocblk i={.ioc_cmd=cmd,.ioc_count=n,.ioc_rval=7,.ioc_error=9};memcpy(m->data,&i,sizeof i);m->b_wptr+=sizeof i;
    if(v){mblk_t *d=m->b_cont=allocb(len,0);memcpy(d->data,v,len);d->b_wptr+=len;}
    return m;
}
static mblk_t *call(mblk_t *m,int want){
    tp_iichid_stream_wput(pair+1,m);assert(answer==m&&m->type==want);answer=NULL;return m;
}
static void check(mblk_t *m,int err,size_t n){
    call(m,err?M_IOCNAK:M_IOCACK);
    struct iocblk *i=(void*)m->data;
    assert(i->ioc_error==err&&i->ioc_count==n&&i->ioc_rval==(err?-1:0));
    if(n){assert(m->b_cont&&MBLKL(m->b_cont)==n);}
    else assert(!m->b_cont);
    freemsg(m);
}
static void motion(int buttons,int n){
    tp_pointer_event_t e[2]={{.type=1,.value=7},{.type=2,.value=-6}};
    state.ti_input.ic_pointer.buttons=buttons;
    tp_iichid_publish_events(slot,e,n);assert(held==state.ti_published_buttons);
}
static void mux(int n,int fail){
    consms_msg_t *msg=calloc(1,sizeof *msg);
    msg->msg_queue=pair;msg->msg_num_requests=n;
    mblk_t *m=request(VUIDGFORMAT,0,NULL,0);if(fail)budget=0;
    consms_mux_ack(msg,call(m,fail?M_IOCNAK:M_IOCACK));budget=-1;
    if(n==2){
        assert(!answer);int fmt=VUID_FIRM_EVENT;
        m=request(VUIDGFORMAT,sizeof fmt,&fmt,sizeof fmt);m->type=M_IOCACK;
        consms_mux_ack(msg,m);
    }
    assert(answer&&answer->type==(fail&&n==1?M_IOCNAK:M_IOCACK));
    if(answer->type==M_IOCACK)assert(*(int*)answer->b_cont->data==VUID_FIRM_EVENT);
    freemsg(answer);answer=NULL;
}
int main(void){
    dev_t dev=0;
    state.ti_vuid_format=VUID_FIRM_EVENT;state.ti_input.ic_ready=1;
    budget=0;assert(tp_iichid_stream_open(pair,&dev,0,0,NULL)==ENOSR&&!live);
    budget=-1;failstart=EIO;assert(tp_iichid_stream_open(pair,&dev,0,0,NULL)==EIO&&!live);
    failstart=0;assert(!tp_iichid_stream_open(pair,&dev,0,0,NULL));
    assert(tp_iichid_stream_open(pair,&dev,0,0,NULL)==EBUSY&&!live);
    int val=1;uintptr_t addr=0x1234;
    assert(sizeof(struct iocblk)==40&&sizeof(struct copyreq)==48&&sizeof(struct copyresp)==40);
    mblk_t *tiny=request(VUIDGFORMAT,TRANSPARENT,&addr,sizeof addr);
    tiny->db_lim=tiny->b_rptr+sizeof(struct iocblk);
    check(tiny,EINVAL,0);
    uintptr_t zero=0;
    check(request(VUIDGFORMAT,TRANSPARENT,&zero,sizeof zero),EFAULT,0);
    int cmds[]={MSIOBUTTONS,VUIDGFORMAT,VUIDGWHEELCOUNT,MSIOGETPARMS};
    for(int k=0;k<4;k++){
        size_t z=k==3?sizeof(Ms_parms):sizeof(int);
        for(unsigned sz=0;sz<=4;sz++){
            mblk_t *m=request(cmds[k],0,sz?&val:NULL,sz);
            call(m,M_IOCACK);assert(MBLKL(m->b_cont)==z);
            assert(*(int*)m->b_cont->data==(k==0?3:k==1?1:0));freemsg(m);
        }
        mblk_t *m=request(cmds[k],0,NULL,0);budget=0;check(m,ENOSR,0);budget=-1;
        m=call(request(cmds[k],TRANSPARENT,&addr,sizeof addr),M_COPYOUT);
        struct copyreq *r=(void*)m->data;
        assert((uintptr_t)r->cq_addr==addr&&r->cq_size==z&&MBLKL(m->b_cont)==z);
        struct copyresp cr={.cp_cmd=cmds[k]};memcpy(m->data,&cr,sizeof cr);
        m->type=M_IOCDATA;check(m,0,0);
    }
    check(request(VUIDSFORMAT,4,&val,4),0,0);
    val=0;check(request(VUIDSFORMAT,4,&val,4),EINVAL,0);
    check(request(MSIOSETPARMS,0,&val,4),EINVAL,0);
    Ms_parms a={1,2,3};check(request(MSIOSETPARMS,sizeof a,&a,sizeof a),0,0);
    assert(state.ti_ms_parms.speed_limit==3);
    check(request(VUIDSWHEELSTATE,0,NULL,0),ENOTTY,0);
    check(request(0x5678,0,NULL,0),ENOTTY,0);
    check(request(MSIOSRESOLUTION,TRANSPARENT,&val,4),EINVAL,0);
    check(request(MSIOSRESOLUTION,TRANSPARENT,NULL,0),EINVAL,0);
    mblk_t *m=call(request(MSIOSRESOLUTION,TRANSPARENT,&addr,sizeof addr),M_COPYIN);
    assert(!m->b_cont&&state.ti_ms_resolution.height==0);
    struct copyresp cr={.cp_cmd=MSIOSRESOLUTION};memcpy(m->data,&cr,sizeof cr);
    m->type=M_IOCDATA;
    Ms_screen_resolution sr={720,1280};
    m->b_cont=allocb(sizeof sr,0);memcpy(m->b_cont->data,&sr,sizeof sr);m->b_cont->b_wptr+=sizeof sr;
    check(m,0,0);assert(state.ti_ms_resolution.height==720);
    sr.width=-1;check(request(MSIOSRESOLUTION,sizeof sr,&sr,sizeof sr),EINVAL,0);
    m=call(request(MSIOSRESOLUTION,TRANSPARENT,&addr,sizeof addr),M_COPYIN);
    cr.cp_rval=(char*)1;memcpy(m->data,&cr,sizeof cr);m->type=M_IOCDATA;
    tp_iichid_stream_wput(pair+1,m);assert(!answer&&!live);
    state.ti_detaching=1;check(request(VUIDGFORMAT,0,NULL,0),ENXIO,0);state.ti_detaching=0;
    mux(1,0);mux(1,1);mux(2,1);mux(2,0);assert(!live);
    puts("PASS GET auto-probe, SET, copyin/out, NAK, single/mixed lower consms_mux_ack");
    depth=32;motion(1,2);assert(held==1&&depth==48);
    motion(0,0);assert(!held&&depth==64);depth=0;
    motion(3,0);assert(held==3&&live==2);
    motion(3,2);assert(depth==48);
    budget=0;motion(0,0);assert(!held&&depth==80&&!live);budget=-1;
    for(int i=0;i<1000000;i++)motion(i%4,2);
    assert(!live&&depth==80&&state.ti_pressure>2000000);
    depth=0;motion(2,0);assert(held==2&&depth==16);
    for(int i=0;i<500000;i++){
        if(i%11==0&&depth)depth-=16;
        motion((i/23)%4,2);assert(live<=2);
    }
    assert(!tp_iichid_stream_close(pair,0,NULL));assert(!live&&!held&&!pair->open);
    int old=state.ti_sent;motion(0,2);assert(old==state.ti_sent);
    depth=0;assert(!tp_iichid_stream_open(pair,&dev,0,0,NULL));
    assert(!depth&&!held);motion(1,0);assert(held==1);tp_iichid_stream_close(pair,0,NULL);
    assert(!held&&!live&&!tp_iichid_drain_lock&&!tp_iichid_global_lock);
    puts("PASS 1M no reader + 500k slow reader + reserved UP + close/reopen");
}
