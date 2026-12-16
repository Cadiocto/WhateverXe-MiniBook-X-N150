static void drain(int want){
    assert(tail>head);
    vuidReadInput(info);
    assert(head==tail&&keys==want&&!amount&&!wheelkey);
    depth=head=tail=0;
}
static void worker(uint64_t ms){
    tp_iichid_tap_tick(slot,ms);
    assert(!tp_iichid_input_report(&state.ti_input,raw+2,30,ev,4,&n));
    tp_iichid_tap_frame(slot,raw+2,30,ev,&n,ms);
    tp_iichid_publish_events(slot,ev,n);
}
static void light(uint64_t ms){
    one(9,641,321,0);worker(ms);
    one(9,643,320,0);worker(ms+18);
    raw[3]&=~2;worker(ms+48);
    assert(state.ti_input.ic_tap.reason==TP_TAP_ACCEPT);
}
static void pulse_test(void){
    dev_t dev=0;
    init();state.ti_input=core;
    capture=1;depth=head=tail=0;
    assert(!tp_iichid_stream_open(pair,&dev,0,0,NULL));
    /* Negative control. Both events in one Xorg batch yield no click. */
    motion(1,0);motion(0,0);assert(tail==2);drain(0);
    puts("REPRODUCED one Xorg drain of DOWN+UP loses the tap");
    uint64_t base=1000;
    for(int i=0;i<10000;i++,base+=400){
        light(base);assert(tail==1&&state.ti_tap_down&&held==1&&live==1);
        uint64_t at=base+48;
        int delay=i%2?100:10;
        tp_iichid_tap_tick(slot,at+delay);assert(tail==1);
        drain(1);
        assert(!tail&&state.ti_tap_down);
        tp_iichid_tap_tick(slot,at+delay+1);assert(!tail);
        tp_iichid_tap_tick(slot,at+delay+12);assert(!tail);
        tp_iichid_tap_tick(slot,at+delay+28);
        assert(tail==1&&!state.ti_tap_down&&!held&&!live);drain(0);
    }
    int prev=state.ti_sent;
    for(int i=0;i<2;i++){
        budget=i;light(base);budget=-1;base+=400;
        assert(!tail&&!live&&!state.ti_tap_down);
    }
    depth=48;light(base);assert(!tail&&!live&&prev==state.ti_sent);
    base+=400;depth=0;
    light(base);assert(tail==1);budget=0;
    tp_iichid_tap_tick(slot,base+48+179);assert(tail==1);
    tp_iichid_tap_tick(slot,base+48+180);assert(tail==2&&!live&&!held);
    budget=-1;drain(0);
    base+=400;light(base);drain(1);
    one(7,122,515,0);worker(base+65);drain(0);
    raw[29]=1;worker(base+80);drain(1);
    raw[29]=0;worker(base+105);drain(0);
    raw[3]&=~2;worker(base+120);assert(!tail&&!held);
    for(int i=0;i<3;i++){
        base+=400;light(base);drain(1);
        if(i==0)tp_iichid_input_reset_and_publish(slot);
        if(i==1)tp_iichid_poll_stop(slot,1);
        if(i==2)tp_iichid_stream_close(pair,0,NULL);
        assert(!state.ti_tap_down&&!live&&!held);
        if(i<2)drain(0);
        else{assert(tail==1&&queue[0].id==BUT(1)&&!queue[0].value);depth=tail=head=0;}
    }
    assert(!tp_iichid_stream_open(pair,&dev,0,0,NULL));
    tp_iichid_tap_tick(slot,base+500);assert(!tail&&!live);
    tp_iichid_stream_close(pair,0,NULL);assert(!live&&!held);
    puts("PASS 10000 taps in distinct xf86-input-mouse drains (10/100ms), M_READ, pressure, reserved UP, expiry, reset, physical, stop, close/reopen");
}
