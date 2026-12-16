/* User mode accounting for streams resources. Kernel locks and timers are
 * represented here by state assertions. The threaded drain test is separate. */
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tp_iichid_input.h"
#include "tp_vuid_map.h"
typedef unsigned int uint_t;
typedef int boolean_t,cred_t;
#define ASSERT assert
#define B_FALSE 0
#define B_TRUE 1
#define BPRI_HI 1
#define TRANSPARENT 0xffffffffU
#define SO_HIWAT 1
#define SO_LOWAT 2
#define DTRACE_PROBE1(...)
#define DTRACE_PROBE2(...)
#define DTRACE_PROBE3(...)
#define DTRACE_PROBE4(...)
#define TP_IICHID_STREAM_BUTTONS 3
#define TP_IICHID_STREAM_WHEELS 0
#define uniqtime32(t) ((void)(t))
#define getminor(x) ((int)(x))
#define ddi_get_soft_state(x,i) ((i)==0?&device_slot:NULL)
#define WR(q) ((q)+1)
#define qprocson(q) ((q)->open=1)
#define qprocsoff(q) ((q)->open=0)
#define tp_iichid_find_queue_locked(q) ((q)->q_ptr)
#define tp_iichid_find_wqueue_locked(q) ((q)->q_ptr)
#define mutex_enter(x) assert(++*(x)==1)
#define mutex_exit(x) assert(--*(x)==0)
#define FLUSHR 1
#define FLUSHW 2
#define flushq(q,f) ((void)(q))
enum {M_DATA,M_SETOPTS,M_IOCTL,M_IOCACK,M_IOCNAK,M_COPYIN,M_COPYOUT,M_IOCDATA,M_FLUSH};
enum {MSIOBUTTONS=100,MSIOGETPARMS,MSIOSETPARMS,MSIOSRESOLUTION,VUIDGWHEELCOUNT,VUIDSWHEELSTATE};
typedef struct {int jitter_thresh,speed_law,speed_limit;} Ms_parms;
typedef struct {int height,width;} Ms_screen_resolution;
struct stroptions {int so_flags,so_hiwat,so_lowat;};
typedef struct {int vers,id,stateflags;} wheel_state;
#define VUID_WHEEL_STATE_VERS 1
#define VUID_WHEEL_MAX_COUNT 8
#define VUID_WHEEL_STATE_ENABLED 1
typedef struct mb {int type;size_t align;unsigned char data[128],*b_rptr,*b_wptr,*db_lim;
    struct mb *b_cont,*b_datap;} mblk_t;
#define MBLKL(m) ((size_t)((m)->b_wptr-(m)->b_rptr))
#define db_type type
#define DB_TYPE(m) ((m)->type)
typedef struct {void *q_ptr;int open;} queue_t;
typedef struct {int ti_lock,ti_detaching,ti_suspended,ti_stream_open,ti_vuid_format;
    wheel_state ti_wheel_state; Ms_parms ti_ms_parms;Ms_screen_resolution ti_ms_resolution;
    int ti_pressure,ti_sent,ti_alloc_fail;unsigned char ti_published_buttons;
    tp_iichid_input_core_t ti_input;queue_t *ti_readq;mblk_t *ti_release[2];} tp_iichid_t;
static tp_iichid_t state;
static int tp_iichid_global_lock,live,budget=-1,depth;
#ifndef BASELINE
static tp_iichid_t *slot=&state,*device_slot=&state;
static int tp_iichid_drain_lock,high,held,failstart;
#endif
static queue_t pair[2];
static mblk_t *answer;
static mblk_t *allocb(size_t size,int how){
    (void)how;assert(size<=128);
    if(!budget)return NULL;
    if(budget>0)budget--;
    mblk_t *m=calloc(1,sizeof *m);assert(m);live++;
    m->b_rptr=m->b_wptr=m->data;m->b_datap=m;m->db_lim=m->data+size;return m;
}
static void freeb(mblk_t *m){assert(m&&live>0&&!m->b_cont);live--;free(m);}
static void freemsg(mblk_t *m){while(m){mblk_t *c=m->b_cont;m->b_cont=NULL;freeb(m);m=c;}}
static void qreply(queue_t *q,mblk_t *m){assert(q&&!answer&&!state.ti_lock);answer=m;}
#ifdef BASELINE
typedef struct lq { void (*lq_ioc_reply_func)(struct lq *,mblk_t *); } consms_lq_t;
static queue_t *upperqueue;
static int consms_idle_stamp,consmslock;
#define gethrestime_sec() 1
#define consms_mux_find_msg(id) ((void)(id), NULL)
#define consms_mux_copyreq(q,msg,m) abort()
#define M_ERROR 201
#define M_HANGUP 202
static void putnext(queue_t *q,mblk_t *m){
    assert(q==upperqueue&&m->type==M_DATA);depth+=MBLKL(m);freeb(m);
}
#else
static int canputnext(queue_t *q){assert(q->open);return depth<high;}
static void putnext(queue_t *q,mblk_t *m){
    assert(q->open&&!state.ti_lock&&!tp_iichid_global_lock);
    if(m->type==M_SETOPTS){
        struct stroptions *s=(void*)m->data;assert(s->so_flags==3&&s->so_lowat==16);
        high=s->so_hiwat;assert(high==48);
    }else{
        Firm_event e;memcpy(&e,m->data,sizeof e);assert(MBLKL(m)==16&&m->type==M_DATA);
        if(e.id==BUT(1)||e.id==BUT(3)){
            int mask=e.id==BUT(1)?1:2;
            if(e.value){assert(!(held&mask)&&depth<high);held|=mask;}
            else{assert(held&mask);held&=~mask;}
        }else assert(depth<high&&(e.id==LOC_X_DELTA||e.id==LOC_Y_DELTA));
        depth+=16;assert(depth<=high+32);
    }
    freeb(m);
}
static int tp_iichid_poll_start(tp_iichid_t *s){assert(s==slot);return failstart;}
static void tp_iichid_publish_events(tp_iichid_t *,const tp_pointer_event_t *,size_t);
static void tp_iichid_poll_stop(tp_iichid_t *s,int release){
    assert(release);s->ti_input.ic_pointer.buttons=0;tp_iichid_publish_events(s,NULL,0);
}
#endif
typedef struct {mblk_t *rsp_mp;} response_t;
typedef struct {int msg_num_responses,msg_num_requests,msg_id;
    response_t *msg_rsp_list;mblk_t *msg_ack_mp,*msg_request;queue_t *msg_queue;} consms_msg_t;
#define consms_mux_cache_states(m) ((void)(m))
#define consms_mux_max_wheel_report(m) ((void)(m))
#define consms_mux_unlink_msg(m) (m)
#define kmem_free(m,s) free(m)
