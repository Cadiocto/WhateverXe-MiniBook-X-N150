/* Synthetic packets use the verified ID1 layout. Never access a real device. */
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include <string.h>
#include "tp_iichid_input.h"
#include "tp_vuid_map.h"
static tp_iichid_input_core_t core;
static unsigned char raw[32];
static tp_pointer_event_t ev[4];
static size_t n;
static void init(void) {
    tp_hmt_device_t h;
    unsigned char d[686];
    FILE *f=fopen("../post36/tests/layout.hex","r");assert(f);
    for (int i=0;i<686;i++)assert(fscanf(f,"%2hhx",d+i)==1);
    fclose(f);
    assert(!tp_hmt_configure(d,sizeof d,&h));
    assert(!tp_iichid_input_init(&core,&h));
    assert(tp_iichid_input_profile(&core,0x911,0x5288,686));
}
static void begin(int button) {
    memset(raw,0,sizeof raw);raw[0]=32;raw[2]=1;raw[29]=button;
}
static void point(int slot,int id,int x,int y) {
    unsigned char *p=raw+3+5*slot;raw[28]++;
    p[0]=3|(id<<4);p[1]=x;p[2]=x>>8;p[3]=y;p[4]=y>>8;
}
static void one(int id,int x,int y,int button){
    begin(button);point(0,id,x,y);
}
static void pair(int swap,int id,int x,int y,int button){
    begin(button);point(swap,7,125,578);point(1-swap,id,x,y);
}
static void scroll(int swap,int y0,int y1){
    begin(0);point(swap,2,271,y0);point(1-swap,15,559,y1);
}
static void feed(void) {
    assert(!tp_iichid_input_report(&core,raw+2,30,ev,4,&n));
}
static void none(void){feed();assert(n==0);}
static void expect(int type,int value){
    feed();assert(n==1&&(int)ev[0].type==type&&ev[0].value==value);
}
static void clear(void){assert(!tp_iichid_input_reset(&core,ev,4,&n));}
static void arm(void){
    one(7,125,578,0);none();raw[29]=1;expect(3,1);
}
#ifndef HOST_SINK
int main(void) {
    init();arm();
    for (int i=0;i<10000;i++){
        /* Issue 4, confirmed operating on P40. Cross both click zones. */
        int x=125+((i/800)%2 ? 799-i%800 : i%800);
        one(7,x,578,1);feed();
        assert(n<=1&&core.ic_pointer.buttons==1);
        if(n)assert(ev[0].type==1&&abs(ev[0].value)==1);
    }
    raw[29]=0;expect(3,0);
    puts("PASS 10000 single-finger held frames, both zones, one DOWN and UP");
    clear();arm();
    pair(0,0,500,130,1);none();pair(1,0,511,128,1);feed();
#ifdef P40
    assert(n==0&&core.ic_pointer.buttons==1);
    clear();scroll(0,240,240);none();scroll(1,288,288);none();
    puts("P40 REPRODUCED valid second ID suppressed in drag, no two-contact wheel");
#else
    assert(n==2&&ev[0].type==1&&ev[0].value==11&&ev[1].type==2&&ev[1].value==-2);
    assert(core.ic_gesture.anchor==7&&core.ic_pointer.last_contact_id==0);
    for(int i=0;i<50000;i++) {
        pair(i%2,0,512+i%2,128,1);expect(1,i==0||i%2?1:-1);
        assert(core.ic_pointer.buttons==1);
    }
    pair(0,15,1115,599,1);none();
    pair(1,15,1115,597,1);expect(2,-2);
    one(7,955,588,1);none();one(7,958,588,1);expect(1,3);
    pair(0,3,200,300,1);none();
    pair(1,3,200,310,1);expect(2,10);
    one(3,212,300,1);none();one(3,214,300,1);expect(1,2);
    begin(1);none();pair(0,3,510,200,1);none();
    pair(1,3,517,200,1);expect(1,7);
    raw[29]=0;expect(3,0);
    clear();assert(!n);
    one(7,950,588,0);none();raw[29]=1;expect(4,1);
    one(7,160,588,1);expect(1,-790);
    pair(1,2,510,200,1);none();pair(0,2,511,200,1);expect(1,1);
    clear();assert(n==1&&ev[0].type==4&&!ev[0].value);
    puts("PASS long drag, single drag, cross zone, lift/return, changed ID, slots, owner and UP");
    scroll(0,350,380);none();
    for(int i=1;i<=48;i++){
        scroll(i%2,350-i,380-i);
        if(i%24==0)expect(5,1);else none();
    }
    scroll(1,326,356);expect(5,-1);
    for(int i=0;i<2000;i++){
        scroll(i%2,i%2?619:0,i%2?619:0);expect(5,i%2?-3:3);
        none();
    }
    scroll(0,618,618);none();scroll(1,587,619);none();
    one(15,100,100,0);none();one(15,103,101,0);feed();assert(n==2);
    scroll(0,1,1);none();scroll(0,24,24);none();
    raw[3]=0x43;none();
    scroll(1,516,514);none();
    raw[29]=1;none();scroll(0,600,590);raw[29]=1;none();
    raw[29]=0;none();scroll(0,576,566);expect(5,1);
    clear();scroll(0,100,120);none();
    scroll(1,123,144);none();scroll(0,124,144);
    tp_iichid_input_core_t prev=core;
    assert(tp_iichid_input_report(&core,raw+2,30,NULL,0,&n)==TP_IICHID_INPUT_EPOINTER);
    assert(!n&&!memcmp(&core,&prev,sizeof prev));expect(5,-1);
    scroll(0,151,171);point(2,10,89,80);none();scroll(0,200,220);none();
    scroll(1,199,219);raw[3]&=~1;none();scroll(0,120,110);none();
    raw[8]=raw[3];assert(tp_iichid_input_report(&core,raw+2,30,ev,4,&n)==TP_IICHID_INPUT_EBAD_REPORT);
    clear();scroll(0,50,45);none();begin(0);none();
    arm();assert(tp_iichid_input_report(&core,raw+2,29,ev,4,&n)==TP_IICHID_INPUT_EBAD_REPORT);
    clear();assert(n==1&&ev[0].type==3&&!ev[0].value);clear();assert(!n);
    puts("PASS slow signed accumulation, fast clip, transition, ambiguity, ENOSPC, malformed, reset");
#endif
    return 0;
}
#endif
