// SPDX-License-Identifier: MIT
/* llvmpipe output copied to a local XCB protocol fixture. The destination
 * snapshots are CPU copies, never shared GBM or scanout buffers. */
#include "window.h"
#include "probe.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "peer.h"

enum { W = N150_H, H = N150_W };
static uint32_t pixels[H * W];

static void check(xcb_connection_t *c, xcb_void_cookie_t cookie)
{
    assert(cookie.sequence && !xcb_request_check(c, cookie) && !xcb_connection_has_error(c));
}

static void draw(struct n150_canvas *canvas, unsigned slot, unsigned i, xcb_gcontext_t gc)
{
    struct n150_frame *f = canvas->frame[slot];
    assert(f->phase == N150_FREE);
    assert(!n150_canvas_fill(canvas, (struct n150_box){0, 0, N150_W, N150_H}, 0x170801 + i));
    assert(!n150_canvas_fill(canvas, (struct n150_box){(int)i*5, 23, 71, 33}, 0x349871));
    assert(!n150_canvas_submit(canvas, slot, true));
    int rc;
    while ((rc = n150_canvas_poll(canvas)) == N150_PENDING)
        nanosleep(&(struct timespec){0, 1000000}, NULL);
    assert(rc == N150_COMPLETE && f->phase == N150_READY);
    glBindFramebuffer(GL_READ_FRAMEBUFFER, f->write_fb);
    glReadPixels(0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, pixels);
    glBindFramebuffer(GL_READ_FRAMEBUFFER, 0);
    assert(glGetError() == GL_NO_ERROR);
    unsigned patch = 0;
    for (unsigned j = 0; j < W * H; ++j) {
        uint32_t p = pixels[j];
        pixels[j] = ((p & 255) << 16) | (p & 0xff00) | ((p >> 16) & 255);
        if (pixels[j] == 0x349871) ++patch;
        else assert(pixels[j] == 0x170801 + i);
    }
    assert(patch == 71*33);
    for (int y = 0; y < H; y += 40)
        xcb_put_image(f->connection, XCB_IMAGE_FORMAT_Z_PIXMAP, f->pixmap, gc, W, 40,
            0, y, 0, 24, W*40*4, (const uint8_t *)(pixels + y*W));
}

static void verify(struct n150_frame *f)
{
    xcb_get_image_reply_t *r = xcb_get_image_reply(f->connection, xcb_get_image(f->connection,
        XCB_IMAGE_FORMAT_Z_PIXMAP, f->window, 0, 0, W, H, UINT32_MAX), NULL);
    assert(r && r->depth == 24 && xcb_get_image_data_length(r) == sizeof(pixels));
    const uint32_t *actual = (const void *)xcb_get_image_data(r);
    for (unsigned j = 0; j < W * H; ++j)
        assert((actual[j] & 0xffffff) == pixels[j]);
    free(r);
}

/* Both Idle subscriptions see each window event. Route only the selector
 * registered by the owner of the actual pixmap. */
static void retire(struct n150_window *q, struct n150_frame *f, int prior)
{
    xcb_connection_t *c = f->connection;
    int complete = 0, idle = 0, other = 0;
    while (!complete || !idle || !other) {
        xcb_generic_event_t *ev = xcb_wait_for_event(c);
        assert(ev && ev->response_type == XCB_GE_GENERIC);
        xcb_ge_generic_event_t *ge = (void *)ev;
        if (ge->event_type == XCB_PRESENT_COMPLETE_NOTIFY) {
            xcb_present_complete_notify_event_t *e = (void *)ev;
            assert(!complete++ && e->serial == f->serial && e->mode == XCB_PRESENT_COMPLETE_MODE_COPY);
            if (!prior) {
                unsigned serial = e->serial;
                e->serial--;
                assert(!n150_window_event(q,c,ev) && q->pending == serial);
                e->serial = serial;
                e->length--;
                assert(!n150_window_event(q,c,ev) && q->pending == serial);
                e->length++;
                assert(n150_window_event(q,c,ev) == N150_WINDOW_COMPLETE);
                assert(!n150_window_event(q,c,ev));
                assert(f->phase == (idle ? N150_FREE : N150_PRESENT));
            }
        } else {
            assert(ge->event_type == XCB_PRESENT_IDLE_NOTIFY);
            xcb_present_idle_notify_event_t *e = (void *)ev;
            if (e->event != f->selector) {
                assert(!other++ && !n150_window_event(q,c,ev));
            } else {
                assert(!idle++);
                if (prior)
                    assert(n150_idle(f,c,q->opcode,e));
                else {
                    assert(n150_window_event(q,c,ev) == N150_WINDOW_IDLE);
                    assert(!n150_window_event(q,c,ev));
                    assert(!!q->pending == !complete);
                }
            }
        }
        free(ev);
    }
    assert(f->phase == N150_FREE && !q->pending);
    verify(f);
}

void n150_blit_qualify(struct n150_canvas *canvas)
{
    assert(!n150_canvas_mode(canvas, 1, W, H));
    xcb_connection_t *c = peer_start();
    xcb_window_t w = 21;
    xcb_gcontext_t gc = 18;
    const xcb_query_extension_reply_t *ext = xcb_get_extension_data(c,&xcb_present_id);
    assert(ext && ext->present);
    uint32_t selector = 10;
    for (unsigned i = 0; i < 2; ++i) {
        struct n150_frame *f = canvas->frame[i];
        f->connection = c;
        f->window = w;
        f->selector = 11 + i;
        f->pixmap = 22 + i;
    }
    struct n150_window q = {.opcode = ext->major_opcode};
    for (unsigned i = 0; i < 4; ++i) {
        struct n150_frame *f = canvas->frame[i%2];
        draw(canvas,i%2,i,gc);
        assert(!n150_present(f) && f->serial == i/2 + 1);
        retire(&q,f,1);
    }
    puts("PRIOR per-frame Present serials on one XCB test window: 1,1,2,2 (two collisions).");
    struct n150_frame *a = canvas->frame[0], *b = canvas->frame[1];
    assert(n150_window_init(&q,a,b,selector,1));
    assert(n150_window_init(&q,a,b,a->pixmap,2));
    assert(!n150_window_init(&q,a,b,selector,2));
    for (unsigned i = 0; i < 12; ++i) {
        struct n150_frame *f = canvas->frame[i%2];
        assert(n150_window_drained(&q));
        draw(canvas,i%2,i+4,gc);
        assert(!n150_window_drained(&q));
        if (i == 1) {
            uint32_t width = W-1;
            check(c,xcb_configure_window_checked(c,w,XCB_CONFIG_WINDOW_WIDTH,&width));
            assert(n150_window_send(&q,1) && q.serial == 3 && f->serial == 2);
            width = W;
            check(c,xcb_configure_window_checked(c,w,XCB_CONFIG_WINDOW_WIDTH,&width));
        }
        assert(!n150_window_send(&q,i%2) && f->serial == i+3 && q.pending == f->serial);
        assert(n150_window_send(&q,i%2) && !n150_window_drained(&q));
        retire(&q,f,0);
    }
    assert(n150_window_drained(&q) && q.serial == 14);
    puts("FIXED one window, two outputs: serials 3..14, 12 Complete, 12 Idle, 12 unrelated Idle ignored.");
    puts("Resize refused without consuming serial. 16 peer readbacks, 36864000 pixels.");
    for (unsigned i = 0; i < 2; ++i) {
        struct n150_frame *f = canvas->frame[i];
        f->window = f->selector = f->pixmap = f->serial = 0;
        f->connection = NULL;
    }
    peer_end(c);
    puts("Mesa llvmpipe, CPU copy to local XCB peer. No X server, PRIME sharing, Marco session or hardware.");
}
