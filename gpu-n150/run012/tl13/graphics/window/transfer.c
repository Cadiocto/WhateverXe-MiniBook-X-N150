// SPDX-License-Identifier: MIT
#include "transfer.h"

static bool current(EGLDisplay d, EGLContext c)
{
    return d && c && d == eglGetCurrentDisplay() && c == eglGetCurrentContext();
}

static bool same(const struct n150_transfer *t)
{
    const struct n150_scene *s = t->scene;
    const struct n150_frame *f = t->frame;
    return s && f && s->phase == SCENE_HOLD && s->producer == t->producer &&
        s->display == t->display && s->ready == t->source && s->image == t->image &&
        f->context == t->consumer && f->target == t->target;
}

int n150_transfer_send(struct n150_transfer *t, uint64_t serial,
    struct n150_scene *s, struct n150_frame *f)
{
    if (!t || t->phase != TX_EMPTY || serial <= t->serial || !s || !f ||
        s->phase != SCENE_DRAWN || !current(s->display, s->producer) ||
        s->completion || s->loan || !s->image || !s->ready ||
        f->phase != N150_FREE || !f->context || f->context == s->producer ||
        f->fence || !f->target || f->target == s->image ||
        !glIsSync(s->ready) || glGetError() != GL_NO_ERROR)
        return -1;
    *t = (struct n150_transfer){.phase=TX_HOLD, .serial=serial, .scene=s, .frame=f,
        .display=s->display, .producer=s->producer, .consumer=f->context,
        .image=s->image, .target=f->target, .source=s->ready};
    /* Keep the shared-group scene path unavailable during this transfer. */
    s->phase = SCENE_HOLD;
    t->ready = eglCreateSync(t->display, EGL_SYNC_FENCE, NULL);
    glFlush();
    if (!t->ready || glGetError() != GL_NO_ERROR)
        return -1;
    t->phase = TX_SENT;
    return 0;
}

int n150_transfer_draw(struct n150_transfer *t, uint64_t serial,
    struct n150_rotate *pass, bool top)
{
    if (!t || t->phase != TX_SENT || serial != t->serial || !pass ||
        !pass->program || !pass->fbo || !current(t->display, t->consumer))
        return -1;
    t->phase = TX_HOLD;
    if (!same(t) || !t->ready || t->frame->phase != N150_FREE ||
        t->frame->fence || !eglWaitSync(t->display, t->ready, 0))
        return -1;
    /* Adapt the EGL wait to the existing GL importer using a LOCAL sync.
     * The producer GLsync has no meaning in this GL share group. */
    t->acquired = glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE, 0);
    if (!t->acquired || glGetError() != GL_NO_ERROR)
        return -1;
    struct n150_frame *f = t->frame;
    int rc = n150_draw_image(f, pass, t->image, t->acquired, false, top);
    if (!f->fence || f->phase != (rc ? N150_DISCARDING : N150_RENDERING))
        return -1;
    t->completion = f->fence;
    t->phase = TX_BUSY;
    return rc != 0;
}

int n150_transfer_poll(struct n150_transfer *t, uint64_t serial)
{
    if (!t || t->phase != TX_BUSY || serial != t->serial ||
        !current(t->display, t->consumer))
        return -1;
    t->phase = TX_HOLD;
    if (!same(t) || !t->completion || t->frame->fence != t->completion)
        return -1;
    int rc = n150_poll(t->frame);
    if (rc == N150_PENDING) {
        t->phase = TX_BUSY;
        return rc;
    }
    if (rc != N150_COMPLETE && rc != N150_DROPPED)
        return -1;
    t->completion = NULL;
    glDeleteSync(t->acquired);
    t->acquired = NULL;
    t->returned = eglCreateSync(t->display, EGL_SYNC_FENCE, NULL);
    glFlush();
    if (!t->returned || glGetError() != GL_NO_ERROR)
        return -1;
    t->result = rc;
    t->phase = TX_DONE;
    return rc;
}

int n150_transfer_retire(struct n150_transfer *t, uint64_t serial)
{
    if (!t || t->phase != TX_DONE || serial != t->serial ||
        !current(t->display, t->producer))
        return -1;
    t->phase = TX_HOLD;
    if (!same(t) || !t->returned || !t->ready || t->frame->fence ||
        (t->result != N150_COMPLETE && t->result != N150_DROPPED) ||
        t->frame->phase != (t->result == N150_COMPLETE ? N150_READY : N150_FREE))
        return -1;
    EGLint status = eglClientWaitSync(t->display, t->returned, 0, 0);
    if (status == EGL_TIMEOUT_EXPIRED) {
        t->phase = TX_DONE;
        return N150_PENDING;
    }
    if (status != EGL_CONDITION_SATISFIED || !eglDestroySync(t->display, t->returned))
        return -1;
    t->returned = EGL_NO_SYNC;
    if (!eglDestroySync(t->display, t->ready))
        return -1;
    t->ready = EGL_NO_SYNC;
    glDeleteSync(t->source);
    if (glGetError() != GL_NO_ERROR)
        return -1;
    t->scene->ready = NULL;
    t->scene->phase = SCENE_IDLE;
    int rc = t->result;
    *t = (struct n150_transfer){.serial=serial};
    return rc;
}
