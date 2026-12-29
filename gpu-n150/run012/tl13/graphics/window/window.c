// SPDX-License-Identifier: MIT
#include "window.h"

static bool same(const struct n150_window *q, unsigned i)
{
    const struct n150_window_slot *slot = &q->slot[i];
    const struct n150_frame *f = slot->frame;
    return f && f->connection == q->connection && f->window == q->window &&
        f->selector == slot->selector && f->pixmap == slot->pixmap &&
        f->serial == slot->serial && (f->phase == N150_PRESENT) == slot->busy &&
        f->phase != N150_HOLD;
}

int n150_window_init(struct n150_window *q, struct n150_frame *a, struct n150_frame *b,
    uint32_t selector, uint32_t last)
{
    if (!q || q->connection || !a || !b || !a->connection || a->connection != b->connection ||
        a->window != b->window || a->phase != N150_FREE || b->phase != N150_FREE ||
        a->fence || b->fence || a->serial > last || b->serial > last ||
        xcb_connection_has_error(a->connection))
        return -1;
    const uint32_t ids[] = {a->window, selector, a->selector, b->selector, a->pixmap, b->pixmap};
    for (unsigned i = 0; i < sizeof(ids) / sizeof(*ids); ++i) {
        if (!ids[i] || ids[i] == UINT32_MAX)
            return -1;
        for (unsigned j = 0; j < i; ++j)
            if (ids[i] == ids[j])
                return -1;
    }
    const xcb_query_extension_reply_t *ext = xcb_get_extension_data(a->connection, &xcb_present_id);
    if (!ext || !ext->present || !ext->major_opcode || xcb_connection_has_error(a->connection))
        return -1;
    *q = (struct n150_window){
        .connection = a->connection, .window = a->window, .selector = selector,
        .serial = last, .opcode = ext->major_opcode,
        .slot = {{a, a->selector, a->pixmap, a->serial, false},
                 {b, b->selector, b->pixmap, b->serial, false}}
    };
    return 0;
}

int n150_window_send(struct n150_window *q, unsigned i)
{
    if (!q || !q->connection || i > 1 || q->held || q->pending || q->serial == UINT32_MAX ||
        !same(q, 0) || !same(q, 1) || q->slot[i].busy || xcb_connection_has_error(q->connection))
        return -1;
    struct n150_window_slot *slot = &q->slot[i];
    struct n150_frame *f = slot->frame;
    if (f->phase != N150_READY || f->fence)
        return -1;
    /* n150_present increments only once geometry passes. A checked error
     * consumes the serial. No X request means no change to either count. */
    f->serial = q->serial;
    int rc = n150_present(f);
    if (f->serial == q->serial) {
        f->serial = slot->serial;
        return -1;
    }
    slot->serial = q->serial = f->serial;
    if (rc) {
        if (f->phase == N150_HOLD)
            q->held = true;
        return -1;
    }
    q->pending = q->serial;
    slot->busy = true;
    return 0;
}

enum n150_window_result n150_window_event(struct n150_window *q, xcb_connection_t *c,
    const xcb_generic_event_t *event)
{
    if (!q || !c || c != q->connection || q->held || !event ||
        event->response_type != XCB_GE_GENERIC || !same(q, 0) || !same(q, 1))
        return N150_WINDOW_IGNORED;
    const xcb_ge_generic_event_t *ge = (const void *)event;
    if (ge->extension != q->opcode)
        return N150_WINDOW_IGNORED;
    if (ge->event_type == XCB_PRESENT_IDLE_NOTIFY && ge->length == 0) {
        for (unsigned i = 0; i < 2; ++i) {
            struct n150_window_slot *s = &q->slot[i];
            if (s->busy && n150_idle(s->frame, c, q->opcode, (const void *)event)) {
                s->busy = false;
                return N150_WINDOW_IDLE;
            }
        }
    }
    if (ge->event_type != XCB_PRESENT_COMPLETE_NOTIFY || ge->length != 2 || !q->pending)
        return N150_WINDOW_IGNORED;
    const xcb_present_complete_notify_event_t *e = (const void *)event;
    if (e->event != q->selector || e->window != q->window || e->serial != q->pending ||
        e->kind != XCB_PRESENT_COMPLETE_KIND_PIXMAP ||
        (e->mode != XCB_PRESENT_COMPLETE_MODE_COPY && e->mode != XCB_PRESENT_COMPLETE_MODE_FLIP &&
         e->mode != XCB_PRESENT_COMPLETE_MODE_SUBOPTIMAL_COPY &&
         e->mode != XCB_PRESENT_COMPLETE_MODE_SKIP))
        return N150_WINDOW_IGNORED;
    q->pending = 0;
    return e->mode == XCB_PRESENT_COMPLETE_MODE_SKIP ? N150_WINDOW_SKIP : N150_WINDOW_COMPLETE;
}

bool n150_window_drained(const struct n150_window *q)
{
    return q && q->connection && !q->held && !q->pending && !xcb_connection_has_error(q->connection) &&
        same(q, 0) && same(q, 1) && q->slot[0].frame->phase == N150_FREE &&
        q->slot[1].frame->phase == N150_FREE && !q->slot[0].frame->fence && !q->slot[1].frame->fence;
}
