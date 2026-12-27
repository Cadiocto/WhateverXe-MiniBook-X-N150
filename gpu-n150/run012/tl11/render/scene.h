// SPDX-License-Identifier: MIT
#ifndef N150_SCENE_H
#define N150_SCENE_H

#include "composition.h"

enum { SCENE_W = 1920, SCENE_H = 1200, SCENE_SAMPLES = 4 };
enum n150_scene_phase { SCENE_EMPTY, SCENE_IDLE, SCENE_DRAWN, SCENE_LOAN, SCENE_HOLD };

/* Zero initialize. One serialized owner, one dedicated ES 3.1 producer
 * and one dedicated consumer in the same EGL display and GL share group.
 * No object may be modified externally while it is outstanding. */
struct n150_scene {
	enum n150_scene_phase phase;
	EGLDisplay display;
	EGLContext producer;
	GLuint mesh, flat, vao, vbo, ebo;
	GLuint multisample, color, depth, resolve, texture;
	GLfloat samples[SCENE_SAMPLES][2];
	EGLImageKHR image;
	GLsync ready, completion;
	struct n150_frame *loan;
};

/* init, draw and fini run in the producer. Draw leaves immutable RGBA8
 * storage behind a flushed producer fence. HOLD requires owner recovery. */
int n150_scene_init(struct n150_scene *);
int n150_scene_draw(struct n150_scene *, unsigned frame);
int n150_scene_fini(struct n150_scene *);

/* Submit and poll run in the consumer. On SCENE_LOAN the owner must
 * poll here, even after cancellation. Do not separately call n150_poll.
 * A completed output belongs to the caller until discard or Present idle. */
int n150_scene_submit(struct n150_scene *, struct n150_frame *,
    struct n150_rotate *, bool target_row_zero_top);
int n150_scene_poll(struct n150_scene *);

#endif
