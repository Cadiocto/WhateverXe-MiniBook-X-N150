/* Synthetic two-slot device. No captured CHUWI bytes. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tp_ihid_wire.h"
#include "tp_iichid_input.h"
#include "tp_vuid_map.h"
static int failures;
#define T(k,v) do {int good=!!(v); printf("%s %s\n",good?"PASS":"FAIL",k); failures+=!good;} while (0)
#define SLOT 5,13,9,34,161,2,21,0,37,1,9,71,9,66,117,1,149,2,129,2,\
129,3,9,81,37,15,117,4,149,1,129,2,5,1,9,48,38,232,3,117,16,129,2,9,49,129,2,192
static const uint8_t synthetic[]={
 5,13,9,5,161,1,133,7,SLOT,SLOT,
 5,13,9,84,37,2,117,8,149,1,129,2,
 5,9,9,1,9,3,9,2,37,1,117,1,149,3,129,2,149,5,129,3,192,
 5,1,9,2,161,1,133,8,9,48,117,8,149,1,129,6,192};
static uint8_t data[16];
static int bus(void *ctx,uint16_t addr,const tp_ihid_message_t *m,size_t n){
 if (ctx || n!=1 || addr!=44 || m->length!=16 || m->flags!=TP_IHID_MSG_READ) return 7;
 memcpy(m->data,data,16);return 0;
}
static tp_hid_layout_t layout,copy;
static tp_hmt_device_t h;
static tp_hmt_frame_t decoded;
static tp_iichid_input_core_t core;
static tp_pointer_event_t ev[4];
static size_t count;
static uint8_t r[]={7,0x33,40,0,20,0,0,0,0,0,0,1,0};
static int feed(void){return tp_iichid_input_report(&core,r,sizeof r,ev,4,&count);}
int main(void){
 tp_ihid_bus_ops_t ops={NULL,bus};
 tp_ihid_descriptor_t desc={.hid_desc_length=30,.bcd_version=256,.report_desc_length=9,.max_input_length=16};
 tp_ihid_input_frame_t frame; uint8_t wire[16];int rc;
 for(unsigned i=0;i<65536;i++){
  data[0]=i; data[1]=i>>8;
  int ok=tp_ihid_read_input(&ops,44,&desc,wire,16,&frame,&rc)==TP_IHID_OK;
  if(ok!=(i==0 || (i>=3 && i<=16)) || frame.reset_ack!=(i==0) ||
     (ok && i && frame.payload_length!=i-2)) { T("wire-length",0);continue; }
 }
 T("all-65536-LE-lengths",!failures);
 T("short-buffer",tp_ihid_read_input(&ops,44,&desc,wire,15,&frame,&rc)==TP_IHID_EBUFFER);
 ops.context=&ops;
 T("bus-failure",tp_ihid_read_input(&ops,44,&desc,wire,16,&frame,&rc)==TP_IHID_EBUS && rc==7 && !frame.payload);
 T("synthetic-layout",tp_hid_layout_parse(synthetic,sizeof synthetic,&layout)==TP_HID_LAYOUT_OK);
 T("truncated-descriptor",tp_hid_layout_parse(synthetic,sizeof synthetic-1,&copy)!=TP_HID_LAYOUT_OK);
 T("configure",tp_hmt_configure_layout(&layout,&h)==TP_HMT_OK && h.payload_bytes==12 && h.contact_slots==2);
 if(h.payload_bytes!=12)return 2;
 printf("layout_bytes=%zu\n",sizeof layout);
 T("wrong-ID",tp_hmt_decode(&h,r+1,sizeof r-1,&decoded)!=TP_HMT_OK);
 r[0]=8;T("wrong-ID-same-size",tp_hmt_decode(&h,r,sizeof r,&decoded)!=TP_HMT_OK);r[0]=7;
 T("short",tp_hmt_decode(&h,r,sizeof r-1,&decoded)!=TP_HMT_OK);
 T("long",tp_hmt_decode(&h,r,sizeof r+1,&decoded)!=TP_HMT_OK);
 T("init",!tp_iichid_input_init(&core,&h));
 T("first",!feed()&&!count);
 r[2]=45;r[4]=18;
 T("dx-dy",!feed()&&count==2&&ev[0].value==5&&ev[1].value==-2);
 memcpy(r+6,r+1,5);r[7]=48;r[1]=0x13;r[2]=199;r[11]=2;
 T("preserve-primary",!feed()&&count==1&&ev[0].value==3);
 r[6]=0x33;r[1]=0x33;
 T("duplicate-active-id",feed()==TP_IICHID_INPUT_EBAD_REPORT);
 r[1]=0x13;r[6]=0;r[11]=1;
 T("change-id",!feed()&&!count);
 r[1]=0x11;T("lift",!feed()&&!count);
 r[1]=0x13;r[2]=4;T("recontact",!feed()&&!count);
 r[3]=5;T("out-of-range",feed()==TP_IICHID_INPUT_EBAD_REPORT);r[3]=0;
 r[11]=3;T("bad-count",feed()==TP_IICHID_INPUT_EBAD_REPORT);r[11]=1;
 r[12]=2;T("usage-three-is-not-right",!feed()&&!count);
 r[12]=5;T("both-down",!feed()&&count==2&&ev[0].value==1&&ev[1].value==1);
 T("held",!feed()&&!count);
 r[12]=0;T("atomic-short-output",tp_iichid_input_report(&core,r,sizeof r,ev,1,&count)==TP_IICHID_INPUT_EPOINTER && !count);
 T("both-up",!feed()&&count==2&&!ev[0].value&&!ev[1].value);
 r[12]=5;feed();
 T("reset-release",!tp_iichid_input_reset(&core,ev,4,&count)&&count==2&&!ev[0].value&&!ev[1].value);
 T("reset-idempotent",!tp_iichid_input_reset(&core,ev,4,&count)&&!count);
 copy=layout;copy.fields[3].is_relative=1;
 T("relative-not-absolute",tp_hmt_configure_layout(&copy,&h)!=TP_HMT_OK);
 copy=layout;copy.fields[3].is_signed=1;
 T("signed-not-unsigned",tp_hmt_configure_layout(&copy,&h)!=TP_HMT_OK);
 copy=layout;tp_hid_field_t *b=&copy.fields[11];
 b->usage_count=1;copy.usages[b->usage_first].usage_max=3;
 T("range-layout",tp_hmt_configure_layout(&copy,&h)==TP_HMT_OK);
 r[12]=2;T("range-right",!tp_hmt_decode(&h,r,sizeof r,&decoded)&&decoded.buttons==2);
 copy.usages[b->usage_first].usage_max=1;
 T("missing-right",!tp_hmt_configure_layout(&copy,&h)&&!tp_hmt_decode(&h,r,sizeof r,&decoded)&&!decoded.buttons);
 Firm_event fe;
 T("vuid-size",sizeof fe==16);
 T("x",!tp_vuid_map_event(TP_VUID_REL_X,-4,&fe)&&fe.value==-4&&fe.id==LOC_X_DELTA&&fe.pair_type==FE_PAIR_ABSOLUTE);
 T("y",!tp_vuid_map_event(TP_VUID_REL_Y,3,&fe)&&fe.value==-3&&fe.id==LOC_Y_DELTA);
 T("min-y",tp_vuid_map_event(TP_VUID_REL_Y,INT32_MIN,&fe)!=0);
 T("left",!tp_vuid_map_event(TP_VUID_BUTTON_LEFT,1,&fe)&&fe.id==MS_LEFT&&fe.value==VKEY_DOWN);
 T("right",!tp_vuid_map_event(TP_VUID_BUTTON_RIGHT,0,&fe)&&fe.id==MS_RIGHT&&fe.value==VKEY_UP);
 T("invalid-button",tp_vuid_map_event(TP_VUID_BUTTON_RIGHT,3,&fe)!=0);
 return failures!=0;
}
