// SPDX-License-Identifier: MIT
// X callback trace for the destructors in mesa-release.diff. No X server.
#include <assert.h>
#include <stdio.h>
typedef struct { int shmid; } XShmSegmentInfo;
typedef struct { char *data; } XImage;
typedef struct { int live, detaches, errors; } Display;
struct drisw_drawable { XImage *ximage; XShmSegmentInfo shminfo; };
static int destroy, borrowed;
static void XShmDetach(Display *d, XShmSegmentInfo *info) {
    if (!d->live || info->shmid < 0) d->errors++;
    d->live=0;
    d->detaches++;
}
static void XDestroyImage(XImage *img) {
    destroy++;
    borrowed+=img->data!=NULL;
}
#include "close.inc"

int main(void) {
    char byte=0;
    XImage image={&byte};
    Display live={.live=1}, stale={0};
    struct drisw_drawable first={&image,{0}}, rejected={NULL,{9}};
    before(&first,&live);
    before(&rejected,&stale);
    assert(destroy==1 && borrowed==1 && live.live && !live.detaches);
    assert(stale.errors==1 && stale.detaches==1);
    puts("Old callback trace: live shmid 0 missed, borrowed data at destroy, stale detach reproduced");
    destroy=borrowed=0;
    release_image(&first,&live);
    release_image(&first,&live);
    assert(!first.ximage && first.shminfo.shmid==-1);
    assert(destroy==1 && !borrowed && !live.live && live.detaches==1 && !live.errors);
    stale=(Display){0};
    release_image(&rejected,&stale);
    assert(!stale.detaches && !stale.errors && destroy==1);
    for (int i=0;i<2;i++) {
        image.data=&byte;
        first=(struct drisw_drawable){&image,{i ? 9 : -1}};
        live=(Display){.live=i};
        release_image(&first,&live);
        release_image(&first,&live);
        assert(!first.ximage && first.shminfo.shmid==-1);
        assert(destroy==i+2 && !borrowed && !live.live && live.detaches==i && !live.errors);
    }
    puts("release_image callback trace: shmid 0, 9, -1, rejected image, borrowed data, repeat close PASS");
}
