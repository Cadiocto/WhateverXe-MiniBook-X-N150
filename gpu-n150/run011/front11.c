/* A trace experiment, with the original Mesa mapping functions and a private
 * array for each side of the loader. No display, DRI device or GL library. */
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>
#include <unistd.h>
#include <sys/mman.h>
#define DETECT_OS_POSIX 1
#define PIPE_MAP_READ 1u
#define PIPE_MAP_WRITE 2u
#define PIPE_MAP_READ_WRITE (PIPE_MAP_READ | PIPE_MAP_WRITE)
#define PIPE_MAP_UNSYNCHRONIZED 32u
enum pipe_format { MOCK_XRGB };
struct sw_displaytarget;
struct sw_winsys { int unused; };
struct dri_drawable {
    uint32_t server[32*32];
    unsigned gets, puts;
};
struct drisw_loader_funcs {
    void (*get_image)(struct dri_drawable *,int,int,unsigned,unsigned,unsigned,void *);
    void (*put_image2)(struct dri_drawable *,void *,int,int,unsigned,unsigned,unsigned);
};
#include "front_map11.h"

static void get(struct dri_drawable *d,int x,int y,unsigned w,unsigned h,unsigned stride,void *dst) {
    assert(!x && !y && w==32 && h==32 && stride==128);
    ++d->gets;
    memcpy(dst,d->server,sizeof(d->server));
}
static void put(struct dri_drawable *d,void *src,int x,int y,unsigned w,unsigned h,unsigned stride) {
    assert(!x && !y && w==32 && h==32 && stride==128);
    ++d->puts;
    memcpy(d->server,src,sizeof(d->server));
}

static int replay(unsigned mode) {
    struct dri_drawable d={0};
    struct drisw_loader_funcs ops={.get_image=get,.put_image2=put};
    struct dri_sw_winsys w={.lf=&ops};
    uint32_t local[32*32];
    struct dri_sw_displaytarget dt={
        .width=32,.height=32,.stride=128,.fd=-1,.data=local,
        .front_private=(mode==2)?NULL:&d
    };
    struct sw_displaytarget *t=(struct sw_displaytarget *)&dt;
    for (unsigned j=0;j<32*32;++j) d.server[j]=local[j]=0xff00ff;
    unsigned *tile=dri_sw_displaytarget_map(&w.base,t,PIPE_MAP_READ_WRITE|PIPE_MAP_UNSYNCHRONIZED);
    assert(tile==local);
    unsigned overwritten=0;
    for (int i=0;i<10;++i) {
        const unsigned positions[]={0,31,31*32,32*32-1,15*32+16};
        const unsigned palette[]={0xff0000,0x00ff00,0x0000ff,0xffff00,0x00ffff};
        unsigned at=positions[i%5],expected=palette[(i%5+i/5)%5];
        tile[at]=expected; /* simulate a tile flushed to the client transfer */
        assert(local[at]==expected);
        if (mode==1) put(&d,local,0,0,32,32,128);
        if (mode==3) dri_sw_displaytarget_unmap(&w.base,t);
        unsigned *mapped=dri_sw_displaytarget_map(&w.base,t,PIPE_MAP_READ);
        assert(mapped==local);
        unsigned result=mapped[at];
        overwritten+=result!=expected;
        assert(result==(mode?expected:0xff00ff));
        dri_sw_displaytarget_unmap(&w.base,t);
        if (mode==3 && i!=9)
            tile=dri_sw_displaytarget_map(&w.base,t,PIPE_MAP_READ_WRITE|PIPE_MAP_UNSYNCHRONIZED);
    }
    if (mode!=3) dri_sw_displaytarget_unmap(&w.base,t);
    printf("case=%u gets=%u puts=%u overwritten=%u/10\n",mode,d.gets,d.puts,overwritten);
    return 0;
}
int main(void) {
    for (unsigned m=0;m<4;++m) replay(m);
    return 0;
}
