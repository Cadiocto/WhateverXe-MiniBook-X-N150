// SPDX-License-Identifier: MIT
/* Virtual audio, X replies and wall clock. Real media scheduling and
 * observe() handling. There is no X connection or GPU. */
#include "present.h"
#define xcb_unregister_for_special_event(c,q) ((void)(c),(void)(q))
#define main tl11_tests
#include "timing.c"
#undef main

enum variant { REFERENCE, SILENT, BACK_UST, BACK_MSC, ZERO_UST, ZERO_MSC, OVERFLOW };
static void run_trace(enum variant which)
{
    struct n150_frame f={.phase=N150_READY,.selector=6,.window=7,.pixmap=8};
    int64_t position=0;
    struct n150_screen s={.frame=&f,.audio_clock=which==SILENT?NULL:audio,.audio=&position};
    fixture(&s);
    unsigned count=which==OVERFLOW ? N150_TRACE_ROWS+1 : 300;
    tick=123000;
    FILE *target=which==REFERENCE ? stdout : tmpfile();
    assert(target && n150_video_trace(target,&s)<0);
    for (unsigned j=0;j<count;j++) {
        tick=123000+40000LL*j;
        const int64_t pts=36000000000LL+j*40000LL;
        position=pts+1000+(j%8)*200;
        assert(!present_copy(&s,pts) && s.submitted==j+1);
        xcb_present_idle_notify_event_t i={.response_type=35,.extension=s.opcode,.event_type=2,
            .event=f.selector,.window=f.window,.serial=f.serial,.pixmap=f.pixmap};
        xcb_present_complete_notify_event_t e={.response_type=35,.extension=s.opcode,.length=2,
            .event_type=1,.event=f.selector,.window=f.window,.serial=f.serial,
            .mode=(j==10 || j==11 || j==90) ? XCB_PRESENT_COMPLETE_MODE_SKIP :
                j==97 ? XCB_PRESENT_COMPLETE_MODE_SUBOPTIMAL_COPY : XCB_PRESENT_COMPLETE_MODE_COPY,
            .ust=9000000000LL+40000LL*j,.msc=100+2*j};
        if (j==11) {
            if (which==BACK_UST) e.ust-=40001;
            if (which==BACK_MSC) e.msc-=3;
            if (which==ZERO_UST) e.ust=0;
            if (which==ZERO_MSC) e.msc=0;
        }
        if (j==83) {
            e.ust-=40000;
            e.msc-=2;
        }
        tick+=500;
        e.serial--;
        assert(!observe(&s,&e));
        e.serial++;
        tick+=500;
        assert(observe(&s,(j&1) ? (void *)&i : (void *)&e));
        tick+=1000;
        assert(observe(&s,(j&1) ? (void *)&e : (void *)&i));
        assert(!observe(&s,&i) && !observe(&s,&e));
        assert(f.phase==N150_FREE && s.completed==s.submitted && s.idle==s.submitted);
        if (j+1<count) f.phase=N150_READY;
    }
    assert(n150_video_trace(target,&s)<0 && !n150_video_finish(&s) && s.skipped==3);
    int rc=n150_video_trace(target,&s);
    if (which>=BACK_UST) {
        assert(rc<0 && !ftell(target));
    } else {
        assert(!rc);
        if (which==SILENT) {
            rewind(target);
            char line[256];
            assert(fgets(line,sizeof(line),target));
            for (unsigned j=0;j<count;j++)
                assert(fgets(line,sizeof(line),target) && strstr(line,",0,,\n"));
        }
    }
    if (target!=stdout) assert(!fclose(target));
}

int main(void)
{
    for (enum variant i=REFERENCE;i<=OVERFLOW;i++)
        run_trace(i);
    fprintf(stderr,"Virtual 300-frame video with audio and silent. Clock resets, zeros and overflow refused.\n");
    return 0;
}
