// SPDX-License-Identifier: MIT
#ifndef N150_CANVAS_H
#define N150_CANVAS_H
#include "scene.h"

enum { N150_W = 1920, N150_H = 1200 };
enum n150_canvas_phase { CANVAS_EMPTY, CANVAS_PAUSED, CANVAS_IDLE,
    CANVAS_PAINTING, CANVAS_BUSY, CANVAS_HOLD };
enum n150_motion { N150_PANEL_PIXEL, N150_LOGICAL_PIXEL, N150_LOGICAL_DELTA };

struct n150_dirty {
	struct n150_box box[N150_DIRTY_MAX];
	unsigned count;
	bool top;
};

/* Zero initialize. Keep these objects and both frames private to a serialized
 * owner with one dedicated current GLES 3.1 context. No storage aliases.
 * Use n150_present/idle or n150_discard on completed outputs only. */
struct n150_canvas {
	enum n150_canvas_phase phase;
	EGLDisplay display;
	EGLContext context;
	uint64_t generation;
	struct n150_rotate pass;
	struct n150_scene *scene;
	GLuint tex[2], fb[2]; /* desktop with row zero at top and copy scratch */
	struct n150_frame *frame[2];
	EGLImageKHR image[2];
	GLuint output_fb[2], output_rb[2];
	struct gbm_bo *bo[2];
	struct n150_dirty dirty[2];
	GLsync fence;
	unsigned slot;
	bool valid;
};

/* Caller draws the entire indicated region. Desktop FBO, viewport and
 * scissor are set up in logical coordinates. Leave the scissor in force.
 * A nonzero callback result invalidates the desktop until a full repaint. */
typedef int (*n150_painter)(void *, struct n150_box);

int n150_canvas_init(struct n150_canvas *, struct n150_frame *, struct n150_frame *);
int n150_canvas_fini(struct n150_canvas *);
/* After draining both outputs, publish a strictly newer mode generation.
 * 1 means suspended for unsupported dimensions, 0 means full paint required. */
int n150_canvas_mode(struct n150_canvas *, uint64_t, int physical_w, int physical_h);
/* Only untransformed panel pixel coordinates are rotated. Relative motion
 * arrives in logical axes. The caller supplies the prior logical position. */
int n150_pointer(const struct n150_canvas *, uint64_t, enum n150_motion,
    int x, int y, int *logical_x, int *logical_y);
int n150_paint(struct n150_canvas *, struct n150_box, n150_painter, void *);
/* 0x00RRGGBB, opaque. Source and destination must be fully visible.
 * Copy uses source snapshot semantics, including overlapping rectangles. */
int n150_canvas_fill(struct n150_canvas *, struct n150_box, uint32_t rgb);
int n150_canvas_copy(struct n150_canvas *, struct n150_box src, int dst_x, int dst_y);
/* The scroll rectangle must contain only material moving together. Restore
 * obscured pixels before scrolling, repaint overlays afterwards. */
int n150_scroll(struct n150_canvas *, struct n150_box, int dx, int dy,
    n150_painter, void *);
/* 0 queued, 1 unchanged, -1 rejected or held. Use n150_canvas_poll while
 * BUSY, including after n150_discard. HOLD requires independent recovery. */
int n150_canvas_submit(struct n150_canvas *, unsigned slot, bool target_top);
/* Get the visible damage of a partially clipped window. Reject empty,
 * entirely off-screen or unsupported rectangles (dimensions over 16384). */
int n150_window_damage(struct n150_box, struct n150_box *);
/* Composite a shared, completed SCENE_DRAWN source over the current
 * desktop, then submit. Use only n150_canvas_poll to retire both fences.
 * Restore the old window rectangle before a move or resize. */
int n150_canvas_window(struct n150_canvas *, struct n150_scene *,
    struct n150_box, unsigned slot, bool target_top);
int n150_canvas_poll(struct n150_canvas *);
#endif
