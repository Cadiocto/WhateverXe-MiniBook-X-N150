// SPDX-License-Identifier: MIT
/* Virtual clocks and X replies exercise the player. No X connection or GPU. */
#include "present.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static int64_t tick;
static unsigned sleeps;
static int rejected,disconnected,resize;
static uint32_t selected_mask,options,requests;

static int sample(clockid_t id,struct timespec *t)
{
    assert(id==CLOCK_MONOTONIC);
    t->tv_sec=tick/1000000;
    t->tv_nsec=(tick%1000000)*1000;
    return 0;
}
static int advance(const struct timespec *t,struct timespec *rem)
{
    assert(!rem && t->tv_sec==0 && t->tv_nsec>0 && t->tv_nsec<1000000000);
    tick+=t->tv_nsec/1000;
    assert(++sleeps<100000);
    return 0;
}
static int audio(void *arg,int64_t *us)
{
    *us=arg ? *(int64_t *)arg : tick;
    return 0;
}

static xcb_get_geometry_reply_t *geometry(void)
{
    xcb_get_geometry_reply_t *g=calloc(1,sizeof(*g));
    assert(g);
    g->width=resize ? 1920 : 1200;
    g->height=1920;
    g->depth=24;
    return g;
}

static xcb_generic_error_t *reply(void)
{
    return rejected ? calloc(1,32) : NULL;
}
static xcb_void_cookie_t send_copy(uint32_t value)
{
    options=value;
    requests++;
    return (xcb_void_cookie_t){disconnected ? 0U : 2U};
}

#define clock_gettime sample
#define nanosleep advance
#define xcb_connection_has_error(c) ((c)==NULL)
#define xcb_get_geometry_reply(c,cookie,error) geometry()
#define xcb_request_check(c,cookie) reply()
#define xcb_present_select_input_checked(c,id,w,bits) ((xcb_void_cookie_t){selected_mask=(bits)})
#define xcb_present_pixmap_checked(c,w,p,s,v,u,x,y,t,f,i,o,...) ((void)(s),send_copy(o))
#include "present.c"

static void check_pacing(void)
{
    struct n150_screen s={0};
    tick=123456;
    int64_t pts=INT64_C(36000000000);
    assert(!pace(&s,pts));
    s.submitted++;
    assert(!pace(&s,pts+3200000) && tick==123456+3200000 && sleeps==7);
    tick+=50000;
    assert(!pace(&s,pts+3240000) && s.max_late_us==10000);
    tick=0;
    s=(struct n150_screen){.audio_clock=audio};
    assert(!pace(&s,3500000) && tick==3500000);
    s.submitted++;
    int64_t fixed=tick;
    s.audio=&fixed;
    assert(pace(&s,3600000)<0 && tick-fixed==2000000);
    fixed--;
    assert(pace(&s,3600000)<0);
}

/* The audio clock advances while VPP, the GL fence or the X geometry
 * round trip completes. No X serial should be consumed for stale work. */
static void check_late(void)
{
    struct n150_frame f={.phase=N150_READY,.selector=6,.window=7,.pixmap=8};
    f.connection=(xcb_connection_t *)&f;
    const int64_t pts=INT64_C(36000000000);
    int64_t position=pts;
    struct n150_screen s={.frame=&f,.audio_clock=audio,.audio=&position,
                          .next_pts=pts+40000};
    assert(!pace(&s,pts));
    position=s.next_pts;
    assert(!present_copy(&s,pts) && f.phase==N150_FREE && !requests && !f.serial);
    assert(s.dropped_ready==1 && !s.dropped && !s.submitted && !s.completed && !s.idle);
    f.phase=N150_READY;
    position--;
    assert(present_copy(&s,pts)<0 && !requests && !f.serial && f.phase==N150_READY);
    position+=40000;
    s.next_pts=position+1;
    assert(!present_copy(&s,pts) && requests==1 && f.serial==1 && f.phase==N150_PRESENT);
    assert(s.dropped_ready==1 && s.submitted==1 && s.last_pts==pts);
    /* A last frame is still submitted after its nominal duration. */
    f.phase=N150_READY;
    position+=500000;
    s.next_pts=0;
    assert(!present_copy(&s,pts+40000) && requests==2 && f.serial==2 && f.phase==N150_PRESENT);
    assert(s.dropped_ready==1 && s.submitted==2);
    requests=0;
    puts("A/V late-at-Present, backward clock, next PTS minus 1 us and EOF verified");
}

static void check_present(void)
{
    struct n150_frame f={.phase=N150_READY,.selector=6,.window=7,.pixmap=8};
    f.connection=(xcb_connection_t *)&f;
    struct n150_screen s={.frame=&f,.opcode=150};
    assert(!select_events(&f,1) && selected_mask==6);
    resize=1;
    assert(present_copy(&s,0)<0 && !requests && !f.serial);
    resize=0;
    rejected=1;
    assert(present_copy(&s,0)<0 && requests==1 && f.serial==1 && f.phase==N150_READY);
    rejected=0;
    for (unsigned j=0;j<4;j++) {
        assert(!present_copy(&s,0) && options==XCB_PRESENT_OPTION_COPY && f.phase==N150_PRESENT);
        assert(present_copy(&s,0)<0);
        assert(s.submitted==j+1);
        xcb_present_idle_notify_event_t i={.response_type=35,.extension=s.opcode,.event_type=2,
            .event=f.selector,.window=f.window,.serial=f.serial,.pixmap=f.pixmap};
        xcb_present_complete_notify_event_t e={.response_type=35,.extension=s.opcode,.length=2,
            .event_type=1,.event=f.selector,.window=f.window,.serial=f.serial,
            .mode=j==2 ? XCB_PRESENT_COMPLETE_MODE_SKIP : XCB_PRESENT_COMPLETE_MODE_COPY,
            .ust=INT64_C(9000000000)+j*40000,.msc=100+j};
        e.serial--;
        assert(!observe(&s,&e));
        e.serial++;
        e.kind=1;
        assert(!observe(&s,&e));
        e.kind=0;
        e.length=0;
        assert(!observe(&s,&e));
        e.length=2;
        i.pixmap++;
        assert(!observe(&s,&i));
        i.pixmap--;
        if (j&1) {
            assert(observe(&s,&i) && f.phase==N150_FREE && s.completed<s.submitted);
            assert(observe(&s,&e));
        } else {
            assert(observe(&s,&e) && f.phase==N150_PRESENT);
            assert(observe(&s,&i));
        }
        assert(!observe(&s,&i) && !observe(&s,&e));
        assert(s.completed==s.submitted && s.idle==s.submitted && f.phase==N150_FREE);
        f.phase=N150_READY;
    }
    assert(s.skipped==1 && s.last_ust-s.first_ust==120000 && s.last_msc-s.first_msc==3);
    assert(!select_events(&f,0) && selected_mask==4);
    disconnected=1;
    assert(present_copy(&s,0)<0 && f.phase==N150_HOLD);
}

int main(void)
{
    check_pacing();
    check_late();
    check_present();
    puts("Simulated VFR, audio progress/stall, copy, resize, rejection, HOLD, Complete/Idle and skip verified");
}
