// SPDX-License-Identifier: MIT
#ifndef N150_VIDEO_PRESENT_H
#define N150_VIDEO_PRESENT_H
#include "composition.h"
#include "media.h"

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
};

int n150_video_begin(struct n150_screen *, struct n150_frame *, struct n150_rotate *,
    int (*audio_clock)(void *,int64_t *), void *audio);
int n150_video_screen(void *, const VADRMPRIMESurfaceDescriptor *, int64_t);
int n150_video_finish(struct n150_screen *);
#endif
