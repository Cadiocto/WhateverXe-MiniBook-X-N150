/* SPDX-License-Identifier: MIT */
#ifndef N150_MARCO_PRESENT_H
#define N150_MARCO_PRESENT_H
#include <stdint.h>
#include <X11/Xlib.h>
#include <X11/extensions/Xpresent.h>

/* Two buffers alternate in lockstep with Marco's prev_damage. Complete
 * paces repaint. Only Idle allows writing to a previously sent pixmap.
 * A late event must match the selector, drawable and exact submission. */
struct n150_present_pair {
    uint32_t serial, pending, busy[2];
    Pixmap pixmap[2];
};
static inline int
n150_available(const struct n150_present_pair *q, unsigned b)
{
    return b < 2 && !q->pending && !q->busy[b] && q->serial != UINT32_MAX;
}

static inline uint32_t
n150_reserve(struct n150_present_pair *q, unsigned b, Pixmap pixmap)
{
    if (!pixmap || !n150_available(q, b) ||
        (q->busy[b ^ 1] && q->pixmap[b ^ 1] == pixmap))
        return 0;
    q->pixmap[b] = pixmap;
    q->busy[b] = q->pending = ++q->serial;
    return q->pending;
}

static inline int
n150_complete(struct n150_present_pair *q, XID eid, Window window,
              const XPresentCompleteNotifyEvent *ce)
{
    if (!ce || !eid || !window || ce->send_event || ce->eid != eid ||
        ce->window != window || ce->kind != PresentCompleteKindPixmap ||
        (ce->mode != PresentCompleteModeCopy && ce->mode != PresentCompleteModeFlip &&
         ce->mode != PresentCompleteModeSkip && ce->mode != PresentCompleteModeSuboptimalCopy) ||
        !q->pending || ce->serial_number != q->pending)
        return 0;
    q->pending = 0;
    return 1;
}

static inline int
n150_idle_pixmap(struct n150_present_pair *q, XID eid, Window window,
                 const XPresentIdleNotifyEvent *ie)
{
    if (!ie || !eid || !window || ie->send_event || ie->eid != eid ||
        ie->window != window || !ie->pixmap || !ie->serial_number ||
        ie->idle_fence != None)
        return 0;
    for (unsigned b = 0; b < 2; ++b) {
        if (q->busy[b] == ie->serial_number && q->pixmap[b] == ie->pixmap) {
            q->busy[b] = 0;
            q->pixmap[b] = None;
            return 1;
        }
    }
    return 0;
}

/* Use only after accepting a Skip and requesting full damage. The old
 * flip may still be scanned out until it gets a real replacement. Retry
 * on the skipped slot if necessary. Its own Idle is still mandatory. */
static inline unsigned
n150_retry_slot(const struct n150_present_pair *q, unsigned next)
{
    return next < 2 && q->busy[next] ? (next ^ 1U) : next;
}

/* Called after retiring the old XIDs. Never recycle their serials. */
static inline void
n150_resize(struct n150_present_pair *q)
{
    uint32_t serial = q->serial;
    *q = (struct n150_present_pair){.serial = serial};
}
#endif
