// SPDX-License-Identifier: MIT
#ifndef N150_VIDEO_PRESENT_H
#define N150_VIDEO_PRESENT_H
#include "composition.h"
#include "media.h"

/* Snapshot only the destination. Source FBOs and fences change every frame. */
struct n150_video_binding {
    struct n150_screen *owner;
    struct n150_frame *frame;
    struct n150_rotate *pass;
    void *events;
    uint8_t opcode;
    xcb_connection_t *connection;
    uint32_t selector,window,pixmap,serial;
    struct gbm_bo *bo;
    EGLDisplay display;
    EGLContext context;
    EGLImageKHR target;
    unsigned staging,read_fb,write_fb,rb,program,fbo;
    int orientation;
    int (*audio_clock)(void *,int64_t *);
    void *audio;
};

/* One dedicated EGL context and one n150_bind() destination. The caller
 * keeps all three live until n150_video_finish() succeeds. No other thread
 * consumes Present events for this selector. Zero initialize. */
struct n150_screen {
    struct n150_frame *frame;
    struct n150_rotate *pass;
    EGLImageKHR input;
    void *events;
    uint8_t opcode;
    uint32_t event_stamp;
    int64_t first_pts,start_us,last_pts,max_late_us;
    uint64_t submitted,idle,completed,skipped;
    uint64_t first_ust,last_ust,first_msc,last_msc;
    int64_t last_audio_us;
    int64_t wall_us,cpu_us; /* from begin through the last Complete and Idle */
    int (*audio_clock)(void *,int64_t *media_us);
    void *audio;
    /* Decoded but superseded by a frame already due on the audio clock.
     * These frames never reached VPP or X. Separate from server skips. */
    uint64_t dropped;
    /* During a synchronous screen dispatch only. The next frame is
     * known to be decoded and synchronized. Zero means no successor. */
    int64_t next_pts;
    uint64_t dropped_ready; /* after VPP and GL, before X takes ownership */
    struct n150_video_binding bound;
    bool sampling;
};

/* Compare the addresses before dereferencing the caller's mutable frame.
 * The XCB special queue retains the address of this screen's event_stamp. */
static inline bool
n150_screen_bound(const struct n150_screen *s)
{
    if (!s || s->sampling || s->bound.owner!=s)
        return false;
    const struct n150_video_binding *b=&s->bound;
    const struct n150_frame *f=s->frame;
    const struct n150_rotate *p=s->pass;
    return f && f==b->frame && p && p==b->pass && s->events && s->events==b->events &&
        s->opcode==b->opcode && f->connection==b->connection && f->selector==b->selector &&
        f->window==b->window && f->pixmap==b->pixmap && f->serial==b->serial &&
        f->bo==b->bo && f->display==b->display && f->context==b->context &&
        f->image==b->target && f->target==b->target && f->staging==b->staging &&
        f->read_fb==b->read_fb && f->write_fb==b->write_fb && f->rb==b->rb &&
        p->program==b->program && p->fbo==b->fbo && p->orientation==b->orientation &&
        s->audio_clock==b->audio_clock && s->audio==b->audio;
}

/* A single clock history for the decoder and the final pre-Present wait. */
static inline int
n150_audio_sample(struct n150_screen *s, int64_t *us)
{
    if (s->sampling || !s->audio_clock)
        return -1;
    int64_t next=s->next_pts;
    int (*clock)(void *,int64_t *)=s->audio_clock;
    void *arg=s->audio;
    s->sampling=true;
    int rc=clock(arg,us);
    s->sampling=false;
    if (rc || *us<s->last_audio_us || s->next_pts!=next ||
        s->audio_clock!=clock || s->audio!=arg)
        return -1;
    s->last_audio_us=*us;
    return 0;
}

int n150_video_begin(struct n150_screen *, struct n150_frame *, struct n150_rotate *,
    int (*audio_clock)(void *,int64_t *), void *audio);
int n150_video_screen(void *, const VADRMPRIMESurfaceDescriptor *, int64_t);
int n150_video_finish(struct n150_screen *);
#endif
