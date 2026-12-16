static Mouse mouse={.negativeZ=8,.positiveZ=16,.PostEvent=sink};
static InputInfoPtr info;
static void route(int button,int x,int y,int z){
    head=tail=outx=outy=amount=wheelkey=depth=0;
    state.ti_input=core;
    tp_iichid_publish_events(slot,ev,n);
    if(tail)vuidReadInput(info);
    assert(head==tail&&keys==button&&outx==x&&outy==y);
    assert(amount==abs(z)&&wheelkey==(z>0?8:z<0?16:0));
}
/* PULSE_TEST */
int main(void){
    regression();testwheel();
    for(int i=0;i<5;i++)mouse.buttonMap[i]=1<<i;
    info=calloc(1,sizeof *info);info->fd=99;info->private=&mouse;
    vm.buffer=(void*)&vm.event;
    dev_t dev=0;
    assert(!tp_iichid_stream_open(pair,&dev,0,0,NULL));
    wheel_state w={1,0,0};
    ioctl(99,VUIDSWHEELSTATE,&w);
    assert(vuidMouseWheelInit(info)&&state.ti_wheel_flags==1);
    state.ti_seen_epoch=state.ti_wheel_epoch;
    capture=1;init();arm();route(1,0,0,0);
    one(7,128,580,1);feed();route(1,3,2,0);
    contact_pair(0,0,520,230,1);none();route(1,0,0,0);
    for(int j=0;j<800;j++){
        contact_pair((j+1)%2,0,j%2?520:525,j%2?230:280,1);feed();
        route(1,j%2?-5:5,j%2?-50:50,0);
    }
    raw[29]=0;feed();route(0,0,0,0);
    scroll(0,180,180);none();route(0,0,0,0);
    scroll(1,156,156);feed();route(0,0,0,1);
    scroll(0,556,556);feed();route(0,0,0,-3);
    one(2,901,555,0);feed();route(0,0,0,0);
    raw[29]=1;feed();route(4,0,0,0);
    clear();route(0,0,0,0);
    capture=0;tp_iichid_stream_close(pair,0,NULL);assert(!live&&!held);
    pulse_test();
    free(info);
    puts("PASS xf86-input-mouse 1.9.5 init, reader, button remap, Z branch. X1 held 800 pairs, X3, X4 x1 and X5 x3");
}
