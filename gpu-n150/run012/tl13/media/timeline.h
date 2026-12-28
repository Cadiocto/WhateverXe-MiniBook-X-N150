// SPDX-License-Identifier: MIT
/* Optional fixed storage. All users of struct n150_screen must be rebuilt
 * together. Never call out, allocate or write a file in the dispatch path. */
#ifndef N150_TIMELINE_H
#define N150_TIMELINE_H
#include <stdio.h>
#include <stdint.h>
struct n150_screen;
enum { N150_TRACE_ROWS=512 };
struct n150_stamp {
    int64_t submit,complete,idle,video,audio;
    uint64_t ust,msc;
    uint32_t serial;
    unsigned mode,flags;
};
struct n150_timeline {
    struct n150_stamp rows[N150_TRACE_ROWS];
    uint32_t window,selector,pixmap;
    int invalid,finished,with_audio;
};
int n150_video_trace(FILE *, const struct n150_screen *);
#endif
