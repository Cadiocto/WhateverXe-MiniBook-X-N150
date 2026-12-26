// SPDX-License-Identifier: MIT
#ifndef N150_ROTATE_H
#define N150_ROTATE_H
#include <stdbool.h>

/*
 * Dedicated current GLES 3.1 context with default state and exclusive ownership
 * of texture unit zero. Initialize ctx to zero once. Caller owns and synchronizes
 * two distinct, non-aliasing immutable RGBA8 2D textures. No sRGB conversion.
 * Caller must discard output on error and wait for rendering before reuse.
 * The pass changes viewport, sampler, framebuffer, program and dither state.
 * Row zero can represent either the top or bottom, independently on each side.
 * Output is an offscreen texture. No DRM master, FB mapping or modeset here.
 */
struct n150_rotate {
	unsigned program, fbo;
	int orientation;
};
int n150_rotate_init(struct n150_rotate *ctx);
int n150_rotate_draw(struct n150_rotate *ctx, unsigned desktop, unsigned output,
    bool desktop_top, bool output_top);
void n150_rotate_fini(struct n150_rotate *ctx);
#endif
