// SPDX-License-Identifier: MIT
/* Real pace(), present_copy() and observe() with the staged timing.c peer.
 * No X server or display device. The mock clock advances *inside* geometry(). */
#define main original_timing
#include "timing.c"
#undef main

static void retire(struct n150_screen *s)
{
    struct n150_frame *f=s->frame;
    xcb_present_idle_notify_event_t i={.response_type=35,.extension=s->opcode,.event_type=2,
        .event=f->selector,.window=f->window,.serial=f->serial,.pixmap=f->pixmap};
    xcb_present_complete_notify_event_t e={.response_type=35,.extension=s->opcode,.length=2,
        .event_type=1,.event=f->selector,.window=f->window,.serial=f->serial,
        .mode=XCB_PRESENT_COMPLETE_MODE_COPY,.ust=8000000+tick,.msc=100+f->serial};
    assert(observe(s,&e) && observe(s,&i));
    assert(s->submitted==s->completed && s->submitted==s->idle && f->phase==N150_FREE);
}

static void movie(int64_t first)
{
    struct n150_frame f={.phase=N150_READY,.selector=6,.window=7,.pixmap=8};
    struct n150_screen s={.frame=&f};
    const int64_t offset[]={0,40000,120000,160000,200000,240000};
    const int64_t wait[]={0,1,17000,40001,0,5000};
    fixture(&s);
    tick=123000;
    requests=0;
    for (unsigned j=0;j<6;j++) {
        const int64_t pts=first+offset[j];
        f.phase=N150_READY;
        geometry_delay=wait[j];
        assert(!pace(&s,pts));
        assert(!present_copy(&s,pts) && f.phase==N150_PRESENT);
        assert(requests==j+1 && s.submitted==j+1 && f.serial==j+1);
        assert(tick==123000+offset[j]+wait[j]+(j==4));
#ifdef N150_VIDEO_TRACE
        assert(!s.trace.invalid && s.trace.rows[j].submit==tick);
#endif
#ifdef PRIOR
        assert(s.max_late_us==(j>=4));
#else
        assert(s.max_late_us==wait[j<3 ? j : 3]);
#endif
        retire(&s);
    }
    assert(!s.dropped && !s.dropped_ready && !s.skipped);
    printf("silent first_pts=%lld geometry_peak=40001 reported_peak=%lld us\n",
           (long long)first,(long long)s.max_late_us);
}

static void backward(void)
{
    struct n150_frame f={.phase=N150_READY,.selector=6,.window=7,.pixmap=8};
    struct n150_screen s={.frame=&f};
    fixture(&s);
    requests=0;
    tick=700000;
    geometry_delay=-1;
    assert(!pace(&s,1234));
#ifdef PRIOR
    assert(!present_copy(&s,1234) && requests==1 && f.phase==N150_PRESENT);
    puts("PRIOR backward monotonic sample sent");
#else
    assert(present_copy(&s,1234)<0 && !requests && !f.serial && f.phase==N150_READY);
    geometry_delay=1;
    assert(!present_copy(&s,1234) && requests==1 && !s.max_late_us);
    retire(&s);
    f.phase=N150_READY;
    assert(!pace(&s,41234));
    geometry_delay=-1;
    assert(present_copy(&s,41234)<0 && requests==1 && f.serial==1 && f.phase==N150_READY);
    puts("FIXED backward and pre-deadline samples refused before serial allocation");
#endif
}

int main(void)
{
    movie(0);
    movie(36000000000LL);
    movie(INT64_MAX-240000);
    backward();
    return 0;
}
