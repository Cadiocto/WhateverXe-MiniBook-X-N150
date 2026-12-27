/* SPDX-License-Identifier: MIT
 * Exercise the same dispatch rules against a private X server.
 * No GL or GPU attribution is inferred from Present timing. */
#include "n150-present.h"
#include <X11/extensions/Xrender.h>
#include <X11/Xutil.h>
#include <assert.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>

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
int main(int argc, char **argv)
{
    enum { W=1920,H=1200,N=120 };
    reorder();
    if(argc==1) return 0;
    assert(argc==2 && !strcmp(argv[1],"--private-x"));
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
            if(prev && c->msc>prev+1) lost+=c->msc-prev-1;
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
    printf("Present %d.%d, 1920x1200 XRender, %u Complete, %u Idle, flips=%u skips=%u MSC gaps=%llu\n",
           major,minor,done,idle,flips,skips,(unsigned long long)lost);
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
    XCloseDisplay(d);
    return 0;
}
