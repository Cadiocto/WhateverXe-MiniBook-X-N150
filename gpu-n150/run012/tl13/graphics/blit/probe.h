// SPDX-License-Identifier: MIT
#ifndef N150_BLIT_PROBE_H
#define N150_BLIT_PROBE_H
#include "canvas.h"
/* One-shot test executable only. Pass a newly initialized, paused
 * canvas with private disposable targets. Does not select a driver. */
void n150_blit_qualify(struct n150_canvas *);
#endif
