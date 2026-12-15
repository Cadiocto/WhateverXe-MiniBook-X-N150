"""Compile the production functions with a deterministic fake bus and STREAMS."""
from pathlib import Path
import subprocess, sys, tempfile, shlex
src = Path(sys.argv[1]).resolve()/'usr/src/uts/intel/tp_iichid'
driver = (src/'tp_iichid.c').read_text()
adapter = (src/'tp_ihid_illumos_adapter.c').read_text()

def body(s, name):
    i = s.index('\n'+name+'(') if '\n'+name+'(' in s else s.index('\n '+name+'(')
    return s[s.rindex('\nstatic ',0,i)+1:s.index('\n}',i)+2]+'\n'

code = r'''
#define _DEFAULT_SOURCE
#include <pthread.h>
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <errno.h>
#include "tp_iichid_input.h"
#include "tp_ihid_wire.h"
typedef unsigned uint_t;
typedef int i2c_txn_t,i2c_client_t,i2c_req_flags_t,boolean_t,timeout_id_t,queue_t;
typedef struct {int i2c_error;} i2c_error_t;
typedef struct {int id,value,time;} Firm_event;
typedef int tp_vuid_event_kind_t;
typedef struct {int type; unsigned char *b_wptr; unsigned char data[64];} mblk_t;
#define DB_TYPE(m) ((m)->type)
#define M_DATA 0
#define TP_VUID_BUTTON_LEFT 3
#define TP_VUID_BUTTON_RIGHT 4
#define BPRI_HI 1
#define B_TRUE 1
#define B_FALSE 0
#define CE_WARN 1
#define DTRACE_PROBE1(...)
#define DTRACE_PROBE2(...)
#define DTRACE_PROBE3(...)
#define DTRACE_PROBE4(...)
#define DTRACE_PROBE5(...)
#define ASSERT assert
#define I2C_BUS_LOCK_F_NONBLOCK 1
#define I2C_CORE_E_OK 0
#define TP_IICHID_POLL_ERROR_RESET 3
#define DDI_NOSLEEP 2
#define DDI_SUCCESS 0
#define mutex_enter pthread_mutex_lock
#define mutex_exit pthread_mutex_unlock
#define cv_wait pthread_cond_wait
#define cv_broadcast pthread_cond_broadcast
#define MUTEX_HELD(x) 1
#define ddi_get_lbolt() 0
#define drv_usectohz(x) (x)
static int owner, locked, calls, fail, remaining, live, sent, resets, releases, timeout_count;
static int i2c_bus_lock(int *c,int flags,int **t){
 assert(c && flags==1); if(locked)return 9;locked=1;*t=&owner;return 0;
}
static void i2c_bus_unlock(int *t){assert(t==&owner&&locked);locked=0;}
static bool i2c_client_transfer_tagged(int*t,int*c,uint64_t id,bool*entered,
 const void*w,uint32_t nw,void*r,uint32_t nr,int flags,i2c_error_t*err){
 assert(locked&&t==&owner&&id==42&&nw==2&&nr==686); calls++;*entered=true;return !fail;
}
typedef struct {
 pthread_mutex_t ti_lock;pthread_cond_t ti_cv;
 int ti_poll_enabled,ti_poll_stopping,ti_stream_open,ti_poll_timeout,ti_poll_active;
 int ti_poll_interval_us,ti_sync_init,ti_suspended,ti_recovery_failed,ti_detaching;void *ti_taskq;
 uint_t ti_poll_errors,ti_recoveries,ti_sent,ti_alloc_fail;
 mblk_t *ti_release[2];tp_hid_layout_t *ti_layout;tp_hmt_device_t ti_hmt;
} tp_iichid_t;
static tp_iichid_t sc={.ti_lock=PTHREAD_MUTEX_INITIALIZER,.ti_cv=PTHREAD_COND_INITIALIZER};
static int tp_vuid_map_event(int k,int val,Firm_event *e){e->id=k;e->value=val;return 0;}
static void uniqtime32(int *t){*t=23;}
static mblk_t *allocb(int n,int pri){
 if (remaining==0)return NULL;
 remaining--; live++;mblk_t*m=calloc(1,sizeof *m);m->b_wptr=m->data;return m;
}
static void freeb(mblk_t*m){live--;free(m);}
static void putnext(int *q,mblk_t*m){
 Firm_event e;memcpy(&e,m->data,sizeof e);assert(m->type==M_DATA&&e.time==23);
 sent++;if(!e.value)releases++;freeb(m);
}
static int wait_count;
static int cv_timedwait(pthread_cond_t*c,pthread_mutex_t*m,clock_t d){
 wait_count++;return -1;
}
static void tp_iichid_input_reset_and_publish(tp_iichid_t *s){assert(!s->ti_poll_active);releases++;}
static int tp_iichid_power_reset(tp_iichid_t *s){resets++;return fail;}
static void untimeout(int t){assert(t==77);timeout_count++;}
static void dev_err_dummy(void){}
#define dev_err(...) dev_err_dummy()
static int dispatched;
static void tp_iichid_poll_timeout(void *s);
static void tp_iichid_poll_task(void *s){}
static int timeout(void(*fn)(void*),void*s,long t){assert(t>0);return 77;}
static int ddi_taskq_dispatch(void *q,void(*fn)(void*),void*s,int fl){
 assert(fl==DDI_NOSLEEP);dispatched++;return fail;
}
'''
code += body(adapter,'tp_ihid_try_transfer')
for n in ('schedule_locked','poll_timeout','emit_event','poll_error','other_input','poll_start','poll_stop'):
    code += body(driver,'tp_iichid_'+n)
code += r'''
static void *stopper(void *p){tp_iichid_poll_stop(p,1);return NULL;}
int main(void){
 int c=1;bool entered=true;i2c_error_t e;
 locked=1;
 assert(!tp_ihid_try_transfer(&c,42,&entered,NULL,2,NULL,686,0,&e)&&!entered&&!calls&&locked);
 locked=0;
 for(fail=0;fail<2;fail++){
   assert(tp_ihid_try_transfer(&c,42,&entered,NULL,2,NULL,686,0,&e)==!fail);
   assert(entered&&!locked);
 }
 assert(calls==2);puts("PASS contention and paired unlock including failure");
 for(int k=3;k<=4;k++){
   for(remaining=0;remaining<2;){
     int budget=remaining;
     assert(!tp_iichid_emit_event(&sc,&c,k,1)&&live==0);
     remaining=budget+1;
   }
   assert(tp_iichid_emit_event(&sc,&c,k,1)&&live==1);
   assert(!remaining&&tp_iichid_emit_event(&sc,&c,k,0)&&!live);
 }
 assert(releases==2&&sent==4&&sc.ti_alloc_fail==4);
 puts("PASS both buttons, press allocation faults, guaranteed UP storage");
 tp_hid_layout_t layout={0};sc.ti_layout=&layout;layout.report_count=1;
 layout.reports[0]=(tp_hid_report_t){.report_type=TP_HID_REPORT_INPUT,.report_id=2,.bit_length=64};
 sc.ti_hmt.report_id=1;uint8_t id=2;
 tp_ihid_input_frame_t f={&id,9,0};
 assert(tp_iichid_other_input(&sc,&f));f.payload_length--;assert(!tp_iichid_other_input(&sc,&f));
 f.payload_length++;id=3;assert(!tp_iichid_other_input(&sc,&f));
 puts("PASS alternate declared input ID / truncation / unknown ID");
 fail=0;sc.ti_poll_enabled=1;
 for(int i=0;i<12;i++)tp_iichid_poll_error(&sc);
 assert(resets==3&&sc.ti_recovery_failed&&!sc.ti_poll_enabled);
 sc.ti_poll_stopping=1;tp_iichid_poll_error(&sc);assert(resets==3);
 puts("PASS bounded recovery and stop");
 assert(tp_iichid_poll_start(&sc)==EIO);
 sc.ti_sync_init=sc.ti_stream_open=1;sc.ti_taskq=&c;sc.ti_recovery_failed=0;
 sc.ti_suspended=1;assert(tp_iichid_poll_start(&sc)==EINVAL);sc.ti_suspended=0;
 fail=1;assert(!tp_iichid_poll_start(&sc));tp_iichid_poll_timeout(&sc);
 assert(sc.ti_poll_timeout==77&&!sc.ti_poll_active);
 tp_iichid_poll_stop(&sc,0);assert(timeout_count==1&&!sc.ti_poll_timeout);
 tp_iichid_poll_timeout(&sc);assert(dispatched==1);
 puts("PASS failed dispatch, cancellation, late timeout");
 fail=0;
 for(int i=0;i<200;i++){
  assert(!tp_iichid_poll_start(&sc));tp_iichid_poll_timeout(&sc);
  assert(sc.ti_poll_active);
  pthread_t t;assert(!pthread_create(&t,NULL,stopper,&sc));
  for(;;){
   pthread_mutex_lock(&sc.ti_lock);
   if(sc.ti_poll_stopping && wait_count==i+1)break;
   pthread_mutex_unlock(&sc.ti_lock);sched_yield();
  }
  assert(sc.ti_poll_active&&!sc.ti_poll_enabled);
  sc.ti_poll_active=0;pthread_cond_broadcast(&sc.ti_cv);
  tp_iichid_schedule_locked(&sc);assert(!sc.ti_poll_timeout);
  pthread_mutex_unlock(&sc.ti_lock);pthread_join(t,NULL);
 }
 assert(wait_count==200);puts("PASS 200 concurrent drains including forced timeout, no premature release");
}
'''
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'test.c'
    path.write_text(code)
    exe=path.with_suffix('')
    for cmd in (['cc','-std=c99','-Wall','-Werror','-pthread','-no-pie','-fsanitize=address,undefined','-fno-sanitize-recover=all','-I',str(src),str(path),'-o',str(exe)],[str(exe)]):
        print(shlex.join(cmd),flush=True)
        result=subprocess.run(cmd,timeout=30)
        print('EXIT', result.returncode)
        result.check_returncode()
