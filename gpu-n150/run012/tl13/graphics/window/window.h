/* SPDX-License-Identifier: MIT */
#ifndef N150_WINDOW_H
#define N150_WINDOW_H
#include "composition.h"

/* One serialized producer for a dedicated Present window. Both frames keep
 * their own Idle selector from n150_bind. The owner subscribes a third XID to
 * CompleteNotify. Preserve the high-water serial over resize and rebinding. */
struct n150_window_slot {
    struct n150_frame *frame;
    uint32_t selector, pixmap, serial;
    bool busy;
};
struct n150_window {
    xcb_connection_t *connection;
    uint32_t window, selector, serial, pending;
    uint8_t opcode;
    bool held;
    struct n150_window_slot slot[2];
};
enum n150_window_result {
    N150_WINDOW_IGNORED, N150_WINDOW_IDLE, N150_WINDOW_COMPLETE, N150_WINDOW_SKIP
};
int n150_window_init(struct n150_window *, struct n150_frame *, struct n150_frame *,
    uint32_t complete_selector, uint32_t last_serial);
int n150_window_send(struct n150_window *, unsigned);
enum n150_window_result n150_window_event(struct n150_window *, xcb_connection_t *,
    const xcb_generic_event_t *);
bool n150_window_drained(const struct n150_window *);
#endif
