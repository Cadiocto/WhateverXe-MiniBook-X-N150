// SPDX-License-Identifier: MIT
// Optional companion check with a real XImage and libX11 destructor.
// No display connection. Only the server detach callback is substituted.
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/extensions/XShm.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct drisw_drawable { XImage *ximage; XShmSegmentInfo shminfo; };
static int detaches;
static Bool record_detach(Display *d,XShmSegmentInfo *info) {
    assert(!d && info->shmid>=0);
    detaches++;
    return True;
}
#define XShmDetach record_detach
#include "close.inc"
int main(void) {
    struct drisw_drawable empty={NULL,{.shmid=-1}};
    before(&empty,NULL);
    for (int id=-1;id<=1;id++) {
        unsigned int borrowed[1024]={0};
        XImage *img=calloc(1,sizeof(*img));
        assert(img);
        img->width=img->height=32;
        img->depth=24; img->format=ZPixmap; img->bits_per_pixel=32;
        img->byte_order=LSBFirst; img->bitmap_unit=32;
        img->bitmap_bit_order=LSBFirst; img->bitmap_pad=32;
        img->bytes_per_line=128;
        img->red_mask=0xff0000; img->green_mask=0xff00; img->blue_mask=0xff;
        img->data=(char *)borrowed;
        assert(XInitImage(img) && img->f.destroy_image);
        struct drisw_drawable owner={img,{.shmid=id}};
        XPutPixel(img,31,31,0xbadc0d);
        assert(XGetPixel(img,31,31)==0xbadc0d);
        release_image(&owner,NULL);
        release_image(&owner,NULL);
        assert(!owner.ximage && owner.shminfo.shmid==-1 && detaches==id+1);
        assert(borrowed[1023]==0xbadc0d);
    }
    puts("libX11 XInitImage, XPutPixel, XGetPixel and XDestroyImage with stack-backed image PASS (detach callback only)");
}
