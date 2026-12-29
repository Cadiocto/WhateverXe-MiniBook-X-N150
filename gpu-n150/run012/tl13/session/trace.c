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
    int64_t last_audio_us,wall_us,cpu_us,max_late_us;
    uint64_t dropped,dropped_ready,skipped;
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
    DOUBLE, BACKWARDS, TOO_LONG, NO_RELEASE, FINISH_PENDING, REVERSE_IDLE, REVERSE_COMPLETE, LAST, TIED, ACCOUNT };

static int run(int sound, enum fault fault)
{
    struct n150_frame frame={8,9,10,0};
    struct n150_screen s={.audio_clock=sound,.frame=&frame,.cpu_us=123,.wall_us=250000,
        .max_late_us=2000};
    FILE *target=fault==GOOD ? stdout : tmpfile();
    assert(target);
    unsigned count=fault==GOOD ? 300 : fault==TOO_LONG ? 513 : fault==ACCOUNT ? 6 : 3;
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
        if (fault==ACCOUNT) {
            /* Drops before the first frame and on both sides of a Skip. */
            if (j==0) s.dropped++;
            if (j==1) { s.dropped_ready++; e.mode=XCB_PRESENT_COMPLETE_MODE_SKIP; }
            if (j==2) s.dropped+=2;
            if (j==4) s.dropped_ready+=3;
            if (j==5) e.mode=XCB_PRESENT_COMPLETE_MODE_SKIP;
        }
        s.skipped+=e.mode==XCB_PRESENT_COMPLETE_MODE_SKIP;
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
        if ((j==1 && fault==REVERSE_IDLE) || (j==2 && fault==REVERSE_COMPLETE))
            now--; /* still after submission, earlier than the first event */
        else if (fault!=TIED)
            now+=1000;
        if (j!=1 || fault!=MISSING)
            record_event(&s,(j&1) ? &e : NULL);
        if (j==1 && fault==DOUBLE)
            record_event(&s,&e);
        ++s.idle;
        ++s.completed;
        pts+=fault==ACCOUNT && j==2 ? 80000 : 40000;
    }
    assert(n150_video_trace(target,&s)<0);
    s.trace.finished=1;
    if (fault==NO_RELEASE) --s.idle;
    if (fault==FINISH_PENDING) s.events=&s;
    int rc=n150_video_trace(target,&s);
#if !defined(PRIOR) && !defined(BEFORE_ORDER)
    if (fault==ACCOUNT) {
        /* The last frame is a Skip, 2000 us late versus 1800 us
         * for the last Copy. Exercise both terminal event orders. */
        FILE *probe=tmpfile();
#ifndef BEFORE_TIMES
        assert(probe && n150_video_account(probe,&s)<0 && !ftell(probe));
        s.trace.max_drop_late_us=s.last_audio_us+1;
        assert(n150_video_account(probe,&s)<0 && !ftell(probe));
        /* Final pre-VPP count increase is at row 3, followed by three
         * more submissions and newer ready-drop audio samples. */
        s.trace.max_drop_late_us=s.trace.rows[2].audio+1;
        assert(n150_video_account(probe,&s)<0 && !ftell(probe));
        s.trace.max_drop_late_us=s.trace.rows[2].audio;
        FILE *drop_bound=tmpfile();
        assert(drop_bound && !n150_video_account(drop_bound,&s) && !fclose(drop_bound));
        fprintf(stderr,"Pre-VPP peak above last count increase refused, exact bound accepted\n");
        s.trace.max_drop_late_us=120000;
#endif
        assert(probe);
        unsigned accepted=0;
        for (int order=0;order<2;++order) {
            struct n150_stamp *last=&s.trace.rows[5];
            int64_t tmp=last->idle;
            last->idle=last->complete;
            last->complete=tmp;
            s.wall_us=201999;
            accepted+=!n150_video_account(probe,&s);
            s.wall_us=202000;
            s.max_late_us=1999;
            accepted+=!n150_video_account(probe,&s);
            s.max_late_us=2000;
        }
#ifdef BEFORE_TIMES
        assert(accepted==4 && ftell(probe)>0 && !fclose(probe) && !fclose(target));
        puts("PRIOR 4/4 impossible wall or peak lateness totals exported");
        return rc;
#else
        assert(!accepted && !ftell(probe));
        assert(!n150_video_account(probe,&s) && !fclose(probe));
        fprintf(stderr,"4/4 impossible timing totals refused, exact bounds accepted\n");
        s.wall_us=250000;
#endif
        FILE *details=fopen("events.csv","w");
        assert(details && !n150_video_account(details,&s) && !fclose(details));
        rewind(target);
        int ch;
        while ((ch=fgetc(target))!=EOF)
            putchar(ch);
        assert(!ferror(target) && !fclose(target));
        FILE *invalid=tmpfile();
        assert(invalid);
        s.skipped++;
        assert(n150_video_account(invalid,&s)<0);
        s.skipped--;
        s.dropped_ready++;
        assert(n150_video_account(invalid,&s)<0);
        s.dropped_ready--;
        s.trace.rows[1].dropped=0;
        assert(n150_video_account(invalid,&s)<0);
        s.trace.rows[1].dropped=1;
        s.trace.rows[5].dropped=s.dropped=UINT64_MAX;
        assert(n150_video_account(invalid,&s)<0);
        assert(!ftell(invalid) && !fclose(invalid));
        return rc;
    }
#endif
    if (target!=stdout) {
#if !defined(PRIOR) && !defined(BEFORE_ORDER)
        if (fault!=TIED) assert(rc<0 && !ftell(target));
#endif
        assert(!fclose(target));
    }
    return rc;
}

int main(int argc, char **argv)
{
    assert(argc==2);
#ifdef BEFORE_ORDER
    assert(!run(1,REVERSE_IDLE) && !run(1,REVERSE_COMPLETE));
    puts("PRIOR 2/2 reversed local event timestamps accepted");
    return 0;
#elif defined(BEFORE_TIMES)
    assert(!strcmp(argv[1],"bounds"));
    return run(1,ACCOUNT);
#elif !defined(PRIOR)
    if (!strcmp(argv[1],"account"))
        return run(1,ACCOUNT);
    if (!strcmp(argv[1],"faults")) {
        for (int i=1;i<LAST;i++)
            assert(run(1,(enum fault)i)<0);
        assert(!run(1,TIED));
        printf("%d bad trace states rejected before export\n",LAST-1);
        return 0;
    }
#endif
    assert(!strcmp(argv[1],"av") || !strcmp(argv[1],"silent"));
    assert(!run(!strcmp(argv[1],"av"),GOOD));
    return 0;
}
