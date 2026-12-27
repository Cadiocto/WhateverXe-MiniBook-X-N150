// SPDX-License-Identifier: MIT
#ifndef N150_MEDIA_H
#define N150_MEDIA_H
#include <stdint.h>
#include <va/va.h>
#include <va/va_vpp.h>
#include <va/va_drmcommon.h>

/* The producer has already synchronized VPP. The synchronous consumer must
 * finish its reads before returning or hold an independent dma-buf reference.
 * fd and descriptor are borrowed, not transferred. */
typedef int n150_video_output(void *, const VADRMPRIMESurfaceDescriptor *,
    int64_t pts_us);
/* Validation requires 12 frames and reads every decoded surface back. */
int n150_video_clip(int render_fd, const char *path, const char *codec,
    n150_video_output *, void *opaque);
/* Single video stream. No readback. The consumer owns presentation timing. */
int n150_video_play(int render_fd, const char *path, const char *codec,
    n150_video_output *, void *opaque);
/* Fresh playback session at or after an absolute video PTS (microseconds).
 * Drain the old screen and reset the external audio clock before seeking. */
int n150_video_play_from(int render_fd, const char *path, const char *codec,
    int64_t first_pts_us, n150_video_output *, void *opaque);
int n150_video_device(int);
int n150_output_valid(const VADRMPRIMESurfaceDescriptor *);

struct n150_nv12 {
    const uint8_t *y,*uv;
    unsigned y_stride,uv_stride;
};
struct n150_source {
    VASurfaceID surface;
    uint32_t width,height;
    VAProcColorStandardType standard;
    uint8_t range;
    const struct n150_nv12 *reference;
    uint16_t left,top;
    uint8_t chroma_siting;
};
int n150_video_process(VADisplay, const struct n150_source *, int64_t,
    n150_video_output *, void *);
int n150_output_rect(uint32_t, uint32_t, VARectangle *);
int n150_check_colors(const struct n150_nv12 *, const uint8_t *, uint32_t);
int n150_check_matrix(const struct n150_nv12 *, const uint8_t *, uint32_t,
    VAProcColorStandardType, uint8_t);
#endif
