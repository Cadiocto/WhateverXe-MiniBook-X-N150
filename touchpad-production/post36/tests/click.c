#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tp_iichid_input.h"
#include "tp_vuid_map.h"
static tp_iichid_input_core_t core;
static tp_pointer_event_t ev[4];
static size_t n;
static unsigned char w[32];
static void hex(FILE *fp, unsigned char *b, int size) {
    for(int i=0;i<size;i++)assert(fscanf(fp,"%2hhx",b+i)==1);
}
static unsigned feed(void) {
    assert(!tp_iichid_input_report(&core,w+2,30,ev,4,&n));
    return core.ic_pointer.buttons;
}
static void reset(void) {
    assert(!tp_iichid_input_reset(&core,ev,4,&n));
}
static void point(int x,int y,int sw) {
    memset(w,0,sizeof w);
    w[0]=32;w[2]=1;w[3]=3;w[4]=x;w[5]=x>>8;w[6]=y;w[7]=y>>8;w[28]=1;w[29]=sw;
}
int main(int argc,char **argv) {
    unsigned char desc[686];tp_hmt_device_t h;
    FILE *f=fopen("tests/layout.hex","r");assert(f);hex(f,desc,686);fclose(f);
    assert(!tp_hmt_configure(desc,686,&h));
    assert(!tp_iichid_input_init(&core,&h));
#ifndef BASELINE
    assert(!tp_iichid_input_profile(&core,0x911,0x5287,686));
    assert(!tp_iichid_input_profile(&core,0x911,0x5288,687));
    core.ic_hmt.buttons_bit++;
    assert(!tp_iichid_input_profile(&core,0x911,0x5288,686));
    core.ic_hmt=h;
    assert(tp_iichid_input_profile(&core,0x911,0x5288,686));
#endif
    assert(sizeof(Firm_event)==16);
    if(argc>1) {
        int left=0,right=0,up=0;
        f=fopen(argv[1],"r");assert(f);
        while(fread(w,1,32,f)==32) {
            if(!w[0])reset();else(void)feed();
            for(size_t j=0;j<n;j++)
                if(ev[j].type==3||ev[j].type==4){
                    if(!ev[j].value)up++;
                    else if(ev[j].type==3)left++;else right++;
                }
        }
        printf("raw replay left=%d right=%d releases=%d\n",left,right,up);
        assert(left+right==up);fclose(f);return 0;
    }
    f=fopen("tests/clicks.txt","r");assert(f);
    for(int i=0;i<8;i++){
        unsigned want;assert(fscanf(f,"%u",&want)==1);
        reset();hex(f,w,32);assert(!feed()&&!n);
        hex(f,w,32);
        if(feed()!=want){puts("REJECT wrong physical side");return 33;}
        assert(n>0&&ev[n-1].type==want+2&&ev[n-1].value==1);
        point(want==1?1100:90,600,1);assert(feed()==want);
        w[3]=0x13;assert(feed()==want&&!n);
        w[3]=1;assert(feed()==want&&!n);
        w[29]=0;assert(!feed()&&n==1&&ev[0].type==want+2&&!ev[0].value);
    }
    fclose(f);
    for(int x=693;x<=694;x++)for(int y=464;y<=465;y++){
        reset();point(x,y,0);assert(!feed());w[29]=1;
        assert(feed()==(unsigned)(x==694&&y==465?2:1));
        reset();assert(n==1&&!ev[0].value);reset();assert(!n);
    }
    point(1111,600,1);assert(!feed());assert(!feed());
    w[29]=0;assert(!feed());w[29]=1;w[28]=2;w[8]=0x13;assert(!feed());
    w[28]=1;w[8]=0;assert(!feed());w[3]=1;w[29]=0;assert(!feed());
    w[29]=1;assert(!feed());w[29]=2;assert(feed()==1);
    w[29]=4;assert(feed()==2);w[29]=0;assert(!feed());
    point(1030,580,0);assert(!feed());w[29]=1;
    assert(tp_iichid_input_report(&core,w+2,30,NULL,0,&n)==TP_IICHID_INPUT_EPOINTER);
    assert(feed()==2);reset();assert(n==1&&ev[0].type==4);
    point(1020,550,0);assert(!feed());point(1030,540,0);assert(!feed()&&n==2);
    Firm_event y;assert(!tp_vuid_map_event(TP_VUID_REL_Y,ev[1].value,&y));
    assert(y.id==LOC_Y_DELTA&&y.value==10);
    puts("PASS raw golden left/right drag lift identity boundaries ambiguous reset atomic external Y");
}
