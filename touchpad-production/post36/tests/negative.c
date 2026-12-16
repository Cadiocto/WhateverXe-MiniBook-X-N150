/* P36 negative controls. Prove the old wput cannot negotiate this path. */
int main(void) {
    uintptr_t addr=0x1000;
    state.ti_stream_open=1;state.ti_vuid_format=VUID_FIRM_EVENT;
    pair[1].q_ptr=&state;
    freemsg(call(request(VUIDGFORMAT,0,NULL,0),M_IOCNAK));
    freemsg(call(request(MSIOGETPARMS,0,NULL,0),M_IOCNAK));
    freemsg(call(request(VUIDGFORMAT,TRANSPARENT,&addr,sizeof addr),M_IOCACK));
    consms_lq_t lq={0};pair[0].q_ptr=&lq;upperqueue=pair+1;
    depth=76672;
    for(int i=0;i<2707;i++){
        assert(depth==76672+i*16);
        mblk_t *m=allocb(16,0);m->b_wptr+=16;consmslrput(pair,m);
    }
    assert(depth==119984&&depth>5120);
    puts("P36 consmslrput forwarded 2707 messages past simulated upper high-water");
    assert(!live&&!state.ti_lock&&!tp_iichid_global_lock);
    puts("P36 reproduced empty GET NAK and transparent GET ACK without COPYOUT");
}
