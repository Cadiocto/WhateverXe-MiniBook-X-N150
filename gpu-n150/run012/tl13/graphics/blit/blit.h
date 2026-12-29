// SPDX-License-Identifier: MIT
#ifndef N150_BLIT_H
#define N150_BLIT_H
#include "canvas.h"

enum { N150_BLIT_MAX = 64 };
enum n150_blit_kind { N150_FILL, N150_COPY, N150_SCROLL };
struct n150_blit {
	enum n150_blit_kind kind;
	struct n150_box dst, clip;
	int x, y;
	uint32_t rgb;
};

/* Logical pixels, row zero at top. All rectangles are half-open.
 * FILL uses rgb=0x00RRGGBB and x=y=0.
 * COPY maps the original destination origin to source x,y. rgb=0.
 * SCROLL moves the clipped viewport by x,y and clears exposed pixels to rgb.
 * One serialized owner, one dedicated current GLES context. The caller
 * still owns canvas_submit, poll and output retirement. */
enum n150_blit_status {
	N150_BLIT_OK = 0, N150_BLIT_EMPTY = 1,
	N150_BLIT_INVALID = -1, N150_BLIT_FAILED = -2
};
int n150_blit_batch(struct n150_canvas *, uint64_t generation,
    const struct n150_blit *, unsigned count);
#endif
