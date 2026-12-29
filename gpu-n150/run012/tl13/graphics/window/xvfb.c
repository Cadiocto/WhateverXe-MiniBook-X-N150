// SPDX-License-Identifier: MIT
/* Real Xvfb events, CPU upload of llvmpipe output, no PRIME or GPU. */
#include "window.h"
#include "probe.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { W = N150_H, H = N150_W, ROWS = 40, COUNT = 12 };
static uint8_t rgba[H * W][4];
static uint32_t upload[H * W];

static void checked(xcb_connection_t *c, xcb_void_cookie_t cookie)
{
    assert(cookie.sequence && !xcb_request_check(c,cookie) && !xcb_connection_has_error(c));
}

/* Panel (x,y) maps to logical (y,1199-x). */
static uint32_t expected(unsigned frame, unsigned j)
{
    unsigned x = j/W, y = N150_H-1-j%W;
    return x-5*frame < 71 && y-23 < 33 ? 0x349871 : 0x170801+frame;
}

static void draw(struct n150_canvas *canvas, unsigned frame)
{
    unsigned slot = frame%2;
    struct n150_frame *f = canvas->frame[slot];
    assert(f->phase == N150_FREE);
    assert(!n150_canvas_fill(canvas, (struct n150_box){0,0,N150_W,N150_H}, 0x170801+frame));
    assert(!n150_canvas_fill(canvas, (struct n150_box){5*(int)frame,23,71,33}, 0x349871));
    assert(!n150_canvas_submit(canvas,slot,true));
    int rc;
    while ((rc=n150_canvas_poll(canvas)) == N150_PENDING)
        nanosleep(&(struct timespec){0,1000000},NULL);
    assert(rc == N150_COMPLETE && f->phase == N150_READY);
    glBindFramebuffer(GL_READ_FRAMEBUFFER,f->write_fb);
    glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,rgba);
    glBindFramebuffer(GL_READ_FRAMEBUFFER,0);
    assert(glGetError() == GL_NO_ERROR);
    for (unsigned j=0; j<W*H; ++j) {
        upload[j] = (uint32_t)rgba[j][0]<<16 | (uint32_t)rgba[j][1]<<8 | rgba[j][2];
        assert(upload[j] == expected(frame,j));
    }
}

static void verify_window(struct n150_frame *f, unsigned frame)
{
    xcb_get_image_reply_t *r=xcb_get_image_reply(f->connection,xcb_get_image(f->connection,
        XCB_IMAGE_FORMAT_Z_PIXMAP,f->window,0,0,W,H,UINT32_MAX),NULL);
    assert(r && r->depth==24 && xcb_get_image_data_length(r)==sizeof(upload));
    const uint32_t *pixels=(const void *)xcb_get_image_data(r);
    for (unsigned j=0; j<W*H; ++j)
        assert((pixels[j]&0xffffff) == expected(frame,j));
    free(r);
}

/* Both Idle subscriptions receive callbacks for the window. Require one
 * owner match and one ignored selector, independent of delivery order. */
static unsigned retire(struct n150_window *q, unsigned slot)
{
    xcb_connection_t *c=q->connection;
    unsigned idle=0, other=0, complete=0, early=0;
    for (unsigned i=0; i<3; ++i) {
        xcb_generic_event_t *raw=xcb_wait_for_event(c);
        assert(raw && raw->response_type==XCB_GE_GENERIC);
        const xcb_ge_generic_event_t *ge=(const void *)raw;
        assert(ge->extension==q->opcode);
        enum n150_window_result result=n150_window_event(q,c,raw);
        if (ge->event_type==XCB_PRESENT_COMPLETE_NOTIFY) {
            const xcb_present_complete_notify_event_t *e=(const void *)raw;
            assert(!complete++ && result==N150_WINDOW_COMPLETE);
            assert(e->kind==XCB_PRESENT_COMPLETE_KIND_PIXMAP &&
                   e->mode==XCB_PRESENT_COMPLETE_MODE_COPY && e->serial==q->serial);
        } else {
            assert(ge->event_type==XCB_PRESENT_IDLE_NOTIFY);
            const xcb_present_idle_notify_event_t *e=(const void *)raw;
            assert(e->pixmap==q->slot[slot].pixmap && e->serial==q->serial);
            if (e->event==q->slot[slot].selector) {
                assert(!idle++ && result==N150_WINDOW_IDLE);
                early=!complete;
            } else {
                assert(!other++ && e->event==q->slot[slot^1].selector &&
                       result==N150_WINDOW_IGNORED);
            }
        }
        free(raw);
        assert(!!q->pending == !complete && q->slot[slot].busy == !idle);
        assert(n150_window_drained(q) == (idle && complete));
    }
    assert(idle==1 && other==1 && complete==1 && n150_window_drained(q));
    return early;
}

void n150_blit_qualify(struct n150_canvas *canvas)
{
    assert(!n150_canvas_mode(canvas,1,W,H));
    const char *display=getenv("DISPLAY");
    if (!display) {
        for (unsigned i=0; i<COUNT; ++i) {
            draw(canvas,i);
            assert(!n150_discard(canvas->frame[i%2]));
        }
        printf("CPU only, before Xvfb: %u rotated frames, %u RGB checks. No X events.\n",
               COUNT,COUNT*W*H);
        return;
    }
    assert(getenv("N150_PRIVATE_XVFB") && !strcmp(getenv("N150_PRIVATE_XVFB"),"1"));
    assert(display[0]==':' && display[1] && strspn(display+1,"0123456789")==strlen(display+1));
    int screen=-1;
    xcb_connection_t *c=xcb_connect(display,&screen);
    if (!c || xcb_connection_has_error(c) || screen!=0) {
        fputs("Unable to connect to the private Xvfb screen. Check server.log.\n",stderr);
        if (c)
            xcb_disconnect(c);
        exit(EXIT_FAILURE);
    }
    const xcb_setup_t *setup=xcb_get_setup(c);
    xcb_screen_t *s=xcb_setup_roots_iterator(setup).data;
    assert(s && s->root_depth==24 && s->width_in_pixels==W && s->height_in_pixels==H);
    assert(setup->image_byte_order==XCB_IMAGE_ORDER_LSB_FIRST);
    xcb_format_iterator_t fmt=xcb_setup_pixmap_formats_iterator(setup);
    while (fmt.rem && fmt.data->depth!=24)
        xcb_format_next(&fmt);
    assert(fmt.rem && fmt.data->bits_per_pixel==32);
    xcb_present_query_version_reply_t *v=xcb_present_query_version_reply(
        c,xcb_present_query_version(c,1,0),NULL);
    assert(v && v->major_version>=1);
    printf("Xvfb Present %u.%u, %ux%ux24\n",v->major_version,v->minor_version,W,H);
    free(v);

    xcb_window_t window=xcb_generate_id(c);
    xcb_gcontext_t gc=xcb_generate_id(c);
    uint32_t selector=xcb_generate_id(c);
    checked(c,xcb_create_window_checked(c,24,window,s->root,0,0,W,H,0,
        XCB_WINDOW_CLASS_INPUT_OUTPUT,s->root_visual,0,NULL));
    checked(c,xcb_create_gc_checked(c,gc,window,0,NULL));
    checked(c,xcb_map_window_checked(c,window));
    checked(c,xcb_present_select_input_checked(c,selector,window,
        XCB_PRESENT_EVENT_MASK_COMPLETE_NOTIFY));
    for (unsigned i=0; i<2; ++i) {
        struct n150_frame *f=canvas->frame[i];
        f->window=window;
        f->connection=c;
        f->pixmap=xcb_generate_id(c);
        f->selector=xcb_generate_id(c);
        checked(c,xcb_create_pixmap_checked(c,24,f->pixmap,window,W,H));
        checked(c,xcb_present_select_input_checked(c,f->selector,window,
            XCB_PRESENT_EVENT_MASK_IDLE_NOTIFY));
    }
    struct n150_window q={0};
    assert(!n150_window_init(&q,canvas->frame[0],canvas->frame[1],selector,0));
    unsigned early=0;
    for (unsigned i=0; i<COUNT; ++i) {
        unsigned slot=i%2;
        struct n150_frame *f=canvas->frame[slot];
        assert(n150_window_drained(&q));
        draw(canvas,i);
        for (unsigned y=0; y<H; y+=ROWS)
            checked(c,xcb_put_image_checked(c,XCB_IMAGE_FORMAT_Z_PIXMAP,f->pixmap,gc,
                W,ROWS,0,y,0,24,W*ROWS*4,(const uint8_t *)(upload+y*W)));
        assert(!n150_window_send(&q,slot) && f->serial==i+1 && q.pending==i+1);
        assert(!n150_window_drained(&q) && n150_window_send(&q,slot)<0);
        early+=retire(&q,slot);
        verify_window(f,i);
    }
    assert(n150_window_drained(&q) && q.serial==COUNT);
    checked(c,xcb_present_select_input_checked(c,selector,window,0));
    for (unsigned i=0; i<2; ++i) {
        struct n150_frame *f=canvas->frame[i];
        checked(c,xcb_present_select_input_checked(c,f->selector,window,0));
        checked(c,xcb_free_pixmap_checked(c,f->pixmap));
        f->window=f->selector=f->pixmap=f->serial=0;
        f->connection=NULL;
    }
    checked(c,xcb_free_gc_checked(c,gc));
    checked(c,xcb_destroy_window_checked(c,window));
    assert(!xcb_connection_has_error(c) && !xcb_poll_for_event(c));
    xcb_disconnect(c);
    printf("Xvfb PASS 1..%u, %u Complete Copy, %u owner Idle (%u early), %u unrelated Idle ignored.\n",
           COUNT,COUNT,COUNT,early,COUNT);
    printf("%u window pixels checked after Present. CPU upload, no PRIME, Marco or hardware.\n",
           COUNT*W*H);
}
