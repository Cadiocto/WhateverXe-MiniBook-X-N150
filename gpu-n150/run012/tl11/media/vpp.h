// SPDX-License-Identifier: MIT
#ifndef N150_VPP_PRIVATE_H
#define N150_VPP_PRIVATE_H
#include "media.h"

/* Internal to one decoder on its owner thread. Reuse requires that the
 * consumer has finished all reads when returning success. An independent
 * dma-buf reference alone protects lifetime but does not prevent overwrite. */
struct n150_vpp {
    enum { VPP_NEW, VPP_ACTIVE, VPP_READY, VPP_FAILED, VPP_CLOSED } phase;
    VADisplay va;
    VAConfigID config;
    VAContextID ctx;
    VASurfaceID out;
    n150_video_output *consumer;
    void *opaque;
};

__attribute__((visibility("hidden"))) int n150_vpp_frame(struct n150_vpp *,
    VADisplay, const struct n150_source *, int64_t, n150_video_output *, void *);
__attribute__((visibility("hidden"))) int n150_vpp_close(struct n150_vpp *);
#endif
