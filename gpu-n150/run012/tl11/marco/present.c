/* SPDX-License-Identifier: MIT
 * Exercise the same dispatch rules against a private X server.
 * No GL or GPU attribution is inferred from Present timing. */
#include "n150-present.h"
#include <X11/extensions/Xrender.h>
#include <X11/Xutil.h>
#include <assert.h>
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>

/* A scanout flip can hold its pixmap until replaced. A skipped
 * replacement releases only its own pixmap. Waiting for the old flip
 * can then block forever in the absence of another PresentPixmap. */
static void skip_after_flip(int early)
{
    struct n150_present_pair q={0};
    XPresentIdleNotifyEvent i={.eid=4,.window=8,.serial_number=2,.pixmap=11};
    XPresentCompleteNotifyEvent c={.eid=4,.window=8,.serial_number=1,
        .kind=PresentCompleteKindPixmap,.mode=PresentCompleteModeFlip};
    assert(n150_reserve(&q,0,10)==1 && n150_complete(&q,4,8,&c));
    assert(n150_reserve(&q,1,11)==2);
    unsigned next=0;
    for (unsigned seq=2;seq<=4;seq++) {
        c.mode=PresentCompleteModeSkip;
        c.serial_number=i.serial_number=seq;
        if (early)
            assert(n150_idle_pixmap(&q,4,8,&i) && !n150_available(&q,1));
        assert(n150_complete(&q,4,8,&c));
        next=n150_retry_slot(&q,next);
        if (!early)
            assert(!n150_available(&q,1) && n150_idle_pixmap(&q,4,8,&i));
        assert(n150_available(&q,next) && q.busy[0]==1);
        assert(n150_reserve(&q,next,11)==seq+1);
        next^=1;
    }
    c.mode=PresentCompleteModeFlip;
    c.serial_number=5;
    assert(n150_complete(&q,4,8,&c) && !n150_available(&q,0));
    i.serial_number=1;
    i.pixmap=10;
    assert(n150_idle_pixmap(&q,4,8,&i) && n150_available(&q,0));
    assert(n150_retry_slot(&q,0)==0);
    assert(!n150_available(&q,1) && n150_reserve(&q,0,10)==6);
}

static void reorder(void)
{
    struct n150_present_pair q = {0};
    XPresentIdleNotifyEvent i = {.eid=4,.window=8,.serial_number=1,.pixmap=10};
    XPresentCompleteNotifyEvent c = {.eid=4,.window=8,.serial_number=1};
    assert(n150_reserve(&q,0,10)==1 && !n150_reserve(&q,1,11));
    assert(!n150_complete(&q,5,8,&c) && !n150_complete(&q,4,9,&c));
    c.kind=PresentCompleteKindNotifyMSC;
    assert(!n150_complete(&q,4,8,&c));
    c.kind=PresentCompleteKindPixmap;
    c.mode=255;
    assert(!n150_complete(&q,4,8,&c) && q.pending==1);
    c.mode=PresentCompleteModeCopy;
    assert(n150_complete(&q,4,8,&c) && !n150_available(&q,0));
    assert(!n150_reserve(&q,1,10) && n150_reserve(&q,1,11)==2);
    assert(!n150_complete(&q,4,8,&c));
    c.serial_number=2;
    assert(n150_complete(&q,4,8,&c) && !n150_available(&q,0));
    i.send_event=1;
    assert(!n150_idle_pixmap(&q,4,8,&i));
    i.send_event=0;
    i.pixmap=11;
    assert(!n150_idle_pixmap(&q,4,8,&i));
    i.pixmap=10;
    assert(n150_idle_pixmap(&q,4,8,&i) && !n150_idle_pixmap(&q,4,8,&i));
    assert(n150_reserve(&q,0,10)==3);
    assert(!n150_idle_pixmap(&q,4,8,&i));
    i.serial_number=3;
    assert(n150_idle_pixmap(&q,4,8,&i) && !n150_available(&q,0));
    n150_resize(&q);
    assert(n150_reserve(&q,0,10)==4 && !n150_idle_pixmap(&q,4,8,&i));
    n150_resize(&q);
    q.serial=UINT32_MAX;
    assert(!n150_available(&q,1));
    puts("reorder, selector, window, kind, duplicate, early idle, alias, resize and rollover PASS");
}

static uint64_t usec(clockid_t id)
{
    struct timespec t;
    assert(!clock_gettime(id,&t));
    return (uint64_t)t.tv_sec*1000000+t.tv_nsec/1000;
}
static int compare(const void *a,const void *b)
{
    uint64_t x=*(const uint64_t *)a, y=*(const uint64_t *)b;
    return (x>y)-(x<y);
}
/* Exercise the copy path and compositor queue in two visible windows on
 * the same X screen. Serial numbers deliberately coincide across windows.
 * Both stages request Copy so that each frame can be read back in isolation. */
struct stamp {
    uint64_t submit,complete,idle,ust,msc;
    uint32_t serial;
    Pixmap pixmap;
};
enum { LONG_FRAMES=300 };

struct stage {
    struct stamp log[LONG_FRAMES];
    struct n150_present_pair q;
    Window window;
    XID eid;
    Pixmap pixmap[2];
    Picture picture[2];
};

static uint64_t copy_frame(Display *d,int op,struct stage *s,unsigned b,unsigned index)
{
    uint32_t seq=n150_reserve(&s->q,b,s->pixmap[b]);
    assert(seq==index+1 && index<LONG_FRAMES);
    struct stamp *t=&s->log[index];
    t->serial=seq;
    t->pixmap=s->pixmap[b];
    t->submit=usec(CLOCK_MONOTONIC);
    XPresentPixmap(d,s->window,s->pixmap[b],seq,None,None,0,0,None,None,None,
                   PresentOptionCopy,0,0,0,NULL,0);
    XFlush(d);
    uint64_t ust=0;
    while(!n150_available(&s->q,b)) {
        XEvent ev;
        XNextEvent(d,&ev);
        if(ev.type!=GenericEvent || ev.xcookie.extension!=op ||
           !XGetEventData(d,&ev.xcookie)) continue;
        if(ev.xcookie.evtype==PresentCompleteNotify) {
            XPresentCompleteNotifyEvent *c=ev.xcookie.data;
            assert(n150_complete(&s->q,s->eid,s->window,c));
            assert(c->mode==PresentCompleteModeCopy);
            t->complete=usec(CLOCK_MONOTONIC);
            t->ust=ust=c->ust;
            t->msc=c->msc;
        } else if(ev.xcookie.evtype==PresentIdleNotify) {
            assert(n150_idle_pixmap(&s->q,s->eid,s->window,ev.xcookie.data));
            t->idle=usec(CLOCK_MONOTONIC);
        }
        XFreeEventData(d,&ev.xcookie);
    }
    return ust;
}

static unsigned rgb(const uint8_t *raw,int x,int y)
{
    const uint8_t *p=raw+3*(y*320+x);
    return ((unsigned)p[0]<<16)|((unsigned)p[1]<<8)|p[2];
}

/* The two streams share an X connection. Dump after the timed loop so
 * filesystem latency and the CSV exporter cannot perturb the samples. */
static void dump_trace(const struct stage *s,unsigned count,const char *name)
{
    FILE *out=fopen(name,"wx");
    assert(out);
    fputs("window,selector,pixmap,serial,mode,submit_us,complete_us,idle_us,"
          "ust_us,msc,target_msc,video_pts_us,audio_pts_us\n",out);
    for(unsigned j=0;j<count;j++) {
        const struct stamp *t=&s->log[j];
        assert(t->serial==j+1 && t->complete>=t->submit && t->idle>=t->submit);
        fprintf(out,"%lu,%lu,%lu,%" PRIu32 ",Copy,%" PRIu64 ",%" PRIu64 ",%" PRIu64
                ",%" PRIu64 ",%" PRIu64 ",0,,\n",s->window,s->eid,t->pixmap,t->serial,
                t->submit,t->complete,t->idle,t->ust,t->msc);
    }
    assert(!ferror(out) && !fclose(out));
}

static void movie(Display *d,int op,int screen,XRenderPictFormat *fmt,FILE *frames,int timed)
{
    enum { W=320,H=192 };
    unsigned N=timed ? LONG_FRAMES : 36;
    assert(!timed || frames);
    struct stage s[2]={0};
    for(unsigned k=0;k<2;k++) {
        s[k].window=XCreateSimpleWindow(d,RootWindow(d,screen),k*W,0,W,H,0,0,0);
        XMapWindow(d,s[k].window);
        s[k].eid=XPresentSelectInput(d,s[k].window,PresentIdleNotifyMask|PresentCompleteNotifyMask);
        assert(s[k].eid);
        for(unsigned b=0;b<=k;b++) {
            s[k].pixmap[b]=XCreatePixmap(d,s[k].window,W,H,24);
            s[k].picture[b]=XRenderCreatePicture(d,s[k].pixmap[b],fmt,0,NULL);
        }
    }
    XSync(d,False);
    Picture source=XRenderCreatePicture(d,s[0].window,fmt,0,NULL);
    uint64_t delay[N],ust_delta[N],valid=0;
    uint8_t raw[W*H*3];
    XImage *upload=NULL;
    GC gc=NULL;
    if(frames) {
        upload=XCreateImage(d,DefaultVisual(d,screen),24,ZPixmap,0,NULL,W,H,32,0);
        assert(upload && upload->bytes_per_line>0);
        upload->data=calloc(H,upload->bytes_per_line);
        gc=XCreateGC(d,s[0].pixmap[0],0,NULL);
        assert(upload->data && gc);
    }
    uint64_t start=usec(CLOCK_MONOTONIC),cpu=usec(CLOCK_PROCESS_CPUTIME_ID);
    for(unsigned j=0;j<N;j++) {
        unsigned b=j&1;
        assert(n150_available(&s[0].q,0) && n150_available(&s[1].q,b));
        if(frames) {
            assert(fread(raw,1,sizeof(raw),frames)==sizeof(raw));
            for(int y=0;y<H;y++) for(int x=0;x<W;x++)
                XPutPixel(upload,x,y,rgb(raw,x,y));
            XPutImage(d,s[0].pixmap[0],gc,upload,0,0,0,0,W,H);
        } else {
            XRenderColor color={(j+1)*257,0,65535,65535};
            XRenderFillRectangle(d,PictOpSrc,s[0].picture[0],&color,0,0,W,H);
        }
        uint64_t goal=start+40000ULL*j;
        struct timespec deadline={goal/1000000,goal%1000000*1000};
        int rc;
        do {
            rc=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&deadline,NULL);
        } while(rc==EINTR);
        assert(!rc);
        uint64_t input=copy_frame(d,op,&s[0],0,j);
        int sx=0,sy=0,dx=0,dy=0,w=W,h=H;
        if(frames) {
            /* Emulate a scrolling 16-pixel stripe pattern behind a moving
             * and resized video viewport. Check both the old and new areas. */
            XRenderColor bg[2]={{0,0,0x4444,65535},{0,0x8888,0,65535}};
            for(int y=0;y<H;y++)
                XRenderFillRectangle(d,PictOpSrc,s[1].picture[b],
                                     &bg[((y+3*j)/16)%2],0,y,W,1);
            sx=3*j%64; sy=5*j%48; dx=17*j%64; dy=11*j%48;
            w=W-64-8*(j%5); h=H-48-8*(j%4);
        }
        XRenderComposite(d,PictOpSrc,source,None,s[1].picture[b],sx,sy,0,0,dx,dy,w,h);
        uint64_t output=copy_frame(d,op,&s[1],b,j);
        delay[j]=usec(CLOCK_MONOTONIC)-goal;
        if(input && output>=input) ust_delta[valid++]=output-input;
        if(timed) continue;
        XImage *image=XGetImage(d,s[1].window,0,0,W,H,~0UL,ZPixmap);
        assert(image);
        for(int y=0;y<H;y++) for(int x=0;x<W;x++) {
            unsigned expected=((j+1)<<16)|255;
            if(frames)
                expected=x>=dx && x<dx+w && y>=dy && y<dy+h ?
                    rgb(raw,sx+x-dx,sy+y-dy) : ((y+3*j)&16) ? 0x008800 : 0x000044;
            assert((XGetPixel(image,x,y)&0xffffff)==expected);
        }
        XDestroyImage(image);
    }
    uint64_t cpu_us=usec(CLOCK_PROCESS_CPUTIME_ID)-cpu,wall_us=usec(CLOCK_MONOTONIC)-start;
    if(frames) {
        assert(fgetc(frames)==EOF && !ferror(frames));
        if(timed) {
            dump_trace(s,N,"client.csv");
            dump_trace(s+1,N,"composite.csv");
            printf("Xvfb timed H.264 RGB upload and moving XRender viewport, %u frames, "
                   "client_cpu_us=%" PRIu64 " wall_us=%" PRIu64
                   " (no readback, decode and X server CPU excluded)\n",N,cpu_us,wall_us);
        } else {
            printf("CPU-decoded H.264, XRender scroll, moving viewport, resize, 2211840 pixels, "
                   "client_cpu_us=%llu wall_us=%llu (includes readback)\n",
                   (unsigned long long)(usec(CLOCK_PROCESS_CPUTIME_ID)-cpu),
                   (unsigned long long)(usec(CLOCK_MONOTONIC)-start));
        }
        XDestroyImage(upload);
        XFreeGC(d,gc);
    }
    if(!timed) {
        qsort(delay,N,sizeof(delay[0]),compare);
        printf("25 fps PTS, two X windows, 72 Copy Complete and 72 Idle, 36 RGB frames verified. "
               "PTS-to-output-event us p50=%llu p95=%llu p99=%llu\n",
               (unsigned long long)delay[17],(unsigned long long)delay[34],
               (unsigned long long)delay[35]);
        if(valid==N) {
            qsort(ust_delta,N,sizeof(ust_delta[0]),compare);
            printf("X server input-to-output UST delta us p50=%llu p95=%llu p99=%llu\n",
                   (unsigned long long)ust_delta[17],(unsigned long long)ust_delta[34],
                   (unsigned long long)ust_delta[35]);
        } else {
            puts("X server UST unavailable or nonmonotonic");
        }
    }
    XRenderFreePicture(d,source);
    for(unsigned k=0;k<2;k++) {
        XPresentFreeInput(d,s[k].window,s[k].eid);
        for(unsigned b=0;b<=k;b++) {
            XRenderFreePicture(d,s[k].picture[b]);
            XFreePixmap(d,s[k].pixmap[b]);
        }
        XDestroyWindow(d,s[k].window);
    }
}

int main(int argc, char **argv)
{
    enum { W=1920,H=1200,N=120 };
    reorder();
    skip_after_flip(0);
    skip_after_flip(1);
    puts("Flip, three skips, retained old scanout, late/early Idle and recovery PASS");
    if(argc==1) return 0;
    assert((argc==2 || argc==3 || argc==4) && !strcmp(argv[1],"--private-x"));
    Display *d=XOpenDisplay(NULL);
    int op,base,err,major,minor,screen;
    assert(d && XPresentQueryExtension(d,&op,&base,&err));
    assert(XPresentQueryVersion(d,&major,&minor));
    screen=DefaultScreen(d);
    assert(DefaultDepth(d,screen)==24);
    Window w=XCreateSimpleWindow(d,RootWindow(d,screen),0,0,W,H,0,0,0);
    XMapWindow(d,w);
    XSync(d,False);
    XID eid=XPresentSelectInput(d,w,PresentIdleNotifyMask|PresentCompleteNotifyMask);
    struct n150_present_pair q={0};
    Pixmap p[2];
    Picture pict[2];
    XRenderPictFormat *fmt=XRenderFindStandardFormat(d,PictStandardRGB24);
    assert(fmt && eid);
    for (unsigned b=0;b<2;++b) {
        p[b]=XCreatePixmap(d,w,W,H,24);
        pict[b]=XRenderCreatePicture(d,p[b],fmt,0,NULL);
    }
    unsigned drawn=0,done=0,idle=0,skips=0,flips=0;
    uint64_t start[N],delay[N],lost=0,prev=0;
    uint64_t first_ust=0,last_ust=0,first_msc=0,interval[N-1];
    unsigned samples=0;
    int clock_ok=1;
    uint64_t t0=usec(CLOCK_MONOTONIC),cpu=usec(CLOCK_PROCESS_CPUTIME_ID);
    while(done!=N || idle!=N) {
        unsigned b=drawn&1;
        if(drawn<N && n150_available(&q,b)) {
            start[drawn]=usec(CLOCK_MONOTONIC);
            XRenderColor bg={0,0,0,65535},fg={65535,0,0,65535};
            XRenderFillRectangle(d,PictOpSrc,pict[b],&bg,0,0,W,H);
            XRenderFillRectangle(d,PictOpSrc,pict[b],&fg,drawn*11,drawn*5,320,180);
            uint32_t seq=n150_reserve(&q,b,p[b]);
            assert(seq==drawn+1);
            /* Copy guarantees a final Idle without a replacement flip. */
            unsigned opt=seq==N ? PresentOptionCopy : PresentOptionNone;
            XPresentPixmap(d,w,p[b],seq,None,None,0,0,None,None,None,opt,0,1,0,NULL,0);
            XFlush(d);
            ++drawn;
        }
        XEvent ev;
        XNextEvent(d,&ev);
        if(ev.type!=GenericEvent || ev.xcookie.extension!=op ||
           !XGetEventData(d,&ev.xcookie)) continue;
        if(ev.xcookie.evtype==PresentCompleteNotify) {
            XPresentCompleteNotifyEvent *c=ev.xcookie.data;
            assert(n150_complete(&q,eid,w,c) && c->serial_number==done+1);
            delay[done]=usec(CLOCK_MONOTONIC)-start[done];
            if(!c->ust || (done && (c->msc<=prev || c->ust<=last_ust)))
                clock_ok=0;
            if(!done) {
                first_ust=c->ust;
                first_msc=c->msc;
            } else if(clock_ok) {
                interval[samples++]=c->ust-last_ust;
                lost+=c->msc-prev-1;
            }
            last_ust=c->ust;
            prev=c->msc;
            skips+=c->mode==PresentCompleteModeSkip;
            flips+=c->mode==PresentCompleteModeFlip;
            ++done;
        } else if(ev.xcookie.evtype==PresentIdleNotify) {
            assert(n150_idle_pixmap(&q,eid,w,ev.xcookie.data));
            ++idle;
        }
        XFreeEventData(d,&ev.xcookie);
    }
    cpu=usec(CLOCK_PROCESS_CPUTIME_ID)-cpu;
    uint64_t wall=usec(CLOCK_MONOTONIC)-t0;
    qsort(delay,N,sizeof(delay[0]),compare);
    printf("Present %d.%d, 1920x1200 XRender, %u Complete, %u Idle, flips=%u skips=%u\n",
           major,minor,done,idle,flips,skips);
    if(clock_ok && samples==N-1 && !skips) {
        qsort(interval,samples,sizeof(interval[0]),compare);
        printf("X server %.3f Hz from MSC/UST, MSC gaps=%llu, "
               "interval us p50=%llu p95=%llu p99=%llu\n",
               1000000.0*(prev-first_msc)/(last_ust-first_ust),(unsigned long long)lost,
               (unsigned long long)interval[59],(unsigned long long)interval[113],
               (unsigned long long)interval[117]);
    } else {
        puts("X server cadence unavailable (missing or nonmonotonic UST/MSC, or skips)");
    }
    printf("submit-to-event us p50=%llu p95=%llu p99=%llu client_cpu_us=%llu wall_us=%llu\n",
           (unsigned long long)delay[59],(unsigned long long)delay[113],
           (unsigned long long)delay[118],(unsigned long long)cpu,(unsigned long long)wall);
    XImage *image=XGetImage(d,w,0,0,W,H,~0UL,ZPixmap);
    assert(image && !skips);
    for (int y=0;y<H;y++) for(int x=0;x<W;x++) {
        unsigned inside= x>=119*11 && x<119*11+320 && y>=119*5 && y<119*5+180;
        assert((XGetPixel(image,x,y)&0xffffff)==(inside?0xff0000:0));
    }
    XDestroyImage(image);
    puts("2,304,000 final pixels correct. X protocol path only.");
    XPresentFreeInput(d,w,eid);
    for(unsigned b=0;b<2;b++) { XRenderFreePicture(d,pict[b]); XFreePixmap(d,p[b]); }
    XDestroyWindow(d,w);
    movie(d,op,screen,fmt,NULL,0);
    for(int k=2;k<argc;k++) {
        FILE *frames=fopen(argv[k],"rb");
        assert(frames);
        movie(d,op,screen,fmt,frames,k==3);
        assert(!fclose(frames));
    }
    XCloseDisplay(d);
    return 0;
}
