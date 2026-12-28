// SPDX-License-Identifier: MIT
/* Virtual clocks and staged XCB fields only. Execute the measured code. */
#include "timeline.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
struct n150_frame { uint32_t window,selector,pixmap,serial; };
struct n150_screen {
    struct n150_timeline trace;
    struct n150_frame *frame;
    unsigned submitted,idle,completed;
    int64_t last_audio_us;
    void *events;
    int audio_clock;
};
typedef struct { uint64_t ust,msc; unsigned mode; } xcb_present_complete_notify_event_t;
enum { XCB_PRESENT_COMPLETE_MODE_COPY=0, XCB_PRESENT_COMPLETE_MODE_SKIP=2,
       XCB_PRESENT_COMPLETE_MODE_SUBOPTIMAL_COPY=3 };
static int64_t now;
static int64_t now_us(void) { return now; }
#include "timeline.inc"

enum fault { GOOD, ZERO, ALIAS, NOT_DUE, OLD_PTS, STALE_WINDOW, STALE_SELECTOR,
    STALE_PIXMAP, CLOCK_SOURCE, EARLY, UNKNOWN_MODE, BAD_SERIAL, BAD_AUDIO, MISSING,
    DOUBLE, BACKWARDS, TOO_LONG, NO_RELEASE, FINISH_PENDING, LAST };

static int run(int sound, enum fault fault)
{
    struct n150_frame frame={8,9,10,0};
    struct n150_screen s={.audio_clock=sound,.frame=&frame};
    FILE *target=fault==GOOD ? stdout : tmpfile();
    assert(target);
    unsigned count=fault==GOOD ? 300 : fault==TOO_LONG ? 513 : 3;
    int64_t pts=36000000000LL;
    for (unsigned j=0;j<count;j++) {
        int64_t begin=999999+40000LL*j;
        xcb_present_complete_notify_event_t e={8000000+40000LL*j,600+j*2,
            (j==10 || j==11 || j==90) ? XCB_PRESENT_COMPLETE_MODE_SKIP :
            j==97 ? XCB_PRESENT_COMPLETE_MODE_SUBOPTIMAL_COPY : XCB_PRESENT_COMPLETE_MODE_COPY};
        if (j==83) {
            e.ust-=40000;
            e.msc-=2;
        }
        s.last_audio_us=pts+1000+(j%8)*200;
        ++s.submitted;
        ++frame.serial;
        if (j==1) {
            switch (fault) {
            case ZERO: frame.serial=0; break;
            case ALIAS: frame.window=frame.pixmap; break;
            case NOT_DUE: s.last_audio_us=pts-1; break;
            case OLD_PTS: pts=-1; break;
            case BAD_AUDIO: s.last_audio_us=0; break;
            default: break;
            }
        }
        record_submit(&s,begin,pts);
        if (j==1) {
            switch (fault) {
            case STALE_WINDOW: ++frame.window; break;
            case STALE_SELECTOR: ++frame.selector; break;
            case STALE_PIXMAP: ++frame.pixmap; break;
            case CLOCK_SOURCE: s.audio_clock=!sound; break;
            case EARLY: begin-=3000; break;
            case UNKNOWN_MODE: e.mode=99; break;
            case BAD_SERIAL: frame.serial--; break;
            case BACKWARDS: e.msc=1; break;
            default: break;
            }
        }
        now=begin+1000;
        record_event(&s,(j&1) ? NULL : &e);
        now+=1000;
        if (j!=1 || fault!=MISSING)
            record_event(&s,(j&1) ? &e : NULL);
        if (j==1 && fault==DOUBLE)
            record_event(&s,&e);
        ++s.idle;
        ++s.completed;
        pts+=40000;
    }
    assert(n150_video_trace(target,&s)<0);
    s.trace.finished=1;
    if (fault==NO_RELEASE) --s.idle;
    if (fault==FINISH_PENDING) s.events=&s;
    int rc=n150_video_trace(target,&s);
    if (target!=stdout) {
        assert(!ftell(target));
        assert(!fclose(target));
    }
    return rc;
}

int main(int argc, char **argv)
{
    assert(argc==2);
#ifndef PRIOR
    if (!strcmp(argv[1],"faults")) {
        for (int i=1;i<LAST;i++)
            assert(run(1,(enum fault)i)<0);
        printf("%d bad trace states rejected before export\n",LAST-1);
        return 0;
    }
#endif
    assert(!strcmp(argv[1],"av") || !strcmp(argv[1],"silent"));
    assert(!run(!strcmp(argv[1],"av"),GOOD));
    return 0;
}
