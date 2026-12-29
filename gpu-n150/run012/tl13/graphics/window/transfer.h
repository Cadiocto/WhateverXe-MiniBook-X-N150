// SPDX-License-Identifier: MIT
#ifndef N150_TRANSFER_H
#define N150_TRANSFER_H
#include "scene.h"

/* In-process EGL 1.5. Zero initialize and keep private to a single serialized
 * owner of two dedicated contexts on one display. Require distinct storage.
 * No GL object name, FBO or GLsync is exported to the other context.
 * Retain both contexts, scene and output through retire, including on drop.
 * HOLD requires independent owner recovery. */
enum n150_transfer_phase { TX_EMPTY, TX_SENT, TX_BUSY, TX_DONE, TX_HOLD };
struct n150_transfer {
    enum n150_transfer_phase phase;
    uint64_t serial;
    struct n150_scene *scene;
    struct n150_frame *frame;
    EGLDisplay display;
    EGLContext producer, consumer;
    EGLImageKHR image, target;
    EGLSync ready, returned;
    GLsync source, acquired, completion;
    int result;
};

/* Producer, consumer, consumer, producer in sequence. Both poll and
 * retire can return N150_PENDING. Only after retire can the scene be reused.
 * draw returns 0 when queued, 1 for an already queued cancellation and
 * -1 for rejection or HOLD. Use n150_discard on a queued frame to cancel,
 * then poll and retire. Never call n150_scene_poll on these transfers. */
int n150_transfer_send(struct n150_transfer *, uint64_t, struct n150_scene *, struct n150_frame *);
int n150_transfer_draw(struct n150_transfer *, uint64_t, struct n150_rotate *, bool);
int n150_transfer_poll(struct n150_transfer *, uint64_t);
int n150_transfer_retire(struct n150_transfer *, uint64_t);
#endif
