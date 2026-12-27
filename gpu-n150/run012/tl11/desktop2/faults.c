// SPDX-License-Identifier: MIT
/* Link only into the intentionally faulty test process. */
#include "canvas.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool fault(const char *name)
{
	const char *v = getenv("CANVAS_FAULT");
	return v && !strcmp(v, name);
}

void __real_glBlitFramebuffer(GLint, GLint, GLint, GLint, GLint, GLint, GLint, GLint,
    GLbitfield, GLenum);
void __wrap_glBlitFramebuffer(GLint x0, GLint y0, GLint x1, GLint y1,
    GLint x2, GLint y2, GLint x3, GLint y3, GLbitfield mask, GLenum filter)
{
	/* A missing copy leaves the old viewport under newly painted edges. */
	if (!fault("scroll") && !(fault("layer") && y0 > y1))
		__real_glBlitFramebuffer(x0,y0,x1,y1,x2,y2,x3,y3,mask,filter);
}

void __real_glClearBufferfv(GLenum, GLint, const GLfloat *);
void __wrap_glClearBufferfv(GLenum buffer, GLint index, const GLfloat *value)
{
	if (!fault("fill"))
		__real_glClearBufferfv(buffer, index, value);
}

static bool rotating;
void __real_glScissor(GLint, GLint, GLsizei, GLsizei);
void __wrap_glScissor(GLint x, GLint y, GLsizei w, GLsizei h)
{
	if (rotating && w < N150_H && fault("edge"))
		--w;
	__real_glScissor(x, y, w, h);
}

int __real_n150_draw_damage(struct n150_frame *, struct n150_rotate *, unsigned,
    bool, bool, const struct n150_box *, unsigned);
int __wrap_n150_draw_damage(struct n150_frame *f, struct n150_rotate *p, unsigned src,
    bool source_top, bool top, const struct n150_box *dirty, unsigned count)
{
	if (fault("age") && count == 3) {
		/* Simulate loss of the oldest queued window position. */
		++dirty;
		--count;
	}
	rotating = true;
	int rc = __real_n150_draw_damage(f, p, src, source_top,
	    fault("rotation") ? !top : top, dirty, count);
	rotating = false;
	return rc;
}

static bool fence_failed;
GLsync __real_glFenceSync(GLenum, GLbitfield);
GLsync __wrap_glFenceSync(GLenum target, GLbitfield flags)
{
	if (fault("fence")) {
		fence_failed = true;
		return NULL;
	}
	return __real_glFenceSync(target, flags);
}

static bool borrowed, producer_waited, wait_failed;
void __real_glWaitSync(GLsync, GLbitfield, GLuint64);
void __wrap_glWaitSync(GLsync sync, GLbitfield flags, GLuint64 timeout)
{
	producer_waited = true;
	__real_glWaitSync(sync, fault("producer_wait") ? 1 : flags, timeout);
}

GLenum __real_glClientWaitSync(GLsync, GLbitfield, GLuint64);
GLenum __wrap_glClientWaitSync(GLsync sync, GLbitfield flags, GLuint64 timeout)
{
	if (fault("wait") || (borrowed && fault("layer_wait"))) {
		wait_failed = true;
		return GL_WAIT_FAILED;
	}
	return __real_glClientWaitSync(sync, flags, timeout);
}

static void held(struct n150_canvas *c, struct n150_frame *f, int rc)
{
	bool ok = rc < 0 && c->phase == CANVAS_HOLD && f->phase == N150_HOLD &&
	    c->tex[0] && c->tex[1] && f->target && f->write_fb &&
	    (fault("wait") ? c->fence && f->fence == c->fence : !c->fence && !f->fence) &&
	    n150_discard(f) < 0 && n150_gl_fini(f) < 0 && n150_canvas_fini(c) < 0 &&
	    n150_canvas_mode(c, 9, N150_H, N150_W) < 0;
	if (ok)
		puts("HOLD verified");
	exit(ok ? 3 : 4);
}

int __real_n150_canvas_submit(struct n150_canvas *, unsigned, bool);
int __wrap_n150_canvas_submit(struct n150_canvas *c, unsigned slot, bool top)
{
	int rc = __real_n150_canvas_submit(c, slot, top);
	if (fence_failed && c->valid)
		held(c, c->frame[slot], rc);
	return rc;
}

static void layer_held(struct n150_canvas *c, struct n150_scene *s,
    struct n150_frame *f, int rc)
{
	bool ok = rc < 0 && c->phase == CANVAS_HOLD && f->phase == N150_HOLD &&
	    s->phase == SCENE_HOLD && s->image && s->texture && s->ready &&
	    c->tex[0] && c->tex[1] && f->target && f->write_fb &&
	    (fault("producer_wait") ? !f->src_fb && !f->fence && !c->fence :
	    f->src_fb && c->fence && f->fence == c->fence &&
	    s->completion == c->fence && s->loan == f) &&
	    n150_discard(f) < 0 && n150_gl_fini(f) < 0 && n150_canvas_fini(c) < 0;
	if (ok)
		puts("HOLD verified");
	exit(ok ? 3 : 4);
}

int __real_n150_canvas_window(struct n150_canvas *, struct n150_scene *,
    struct n150_box, unsigned, bool);
int __wrap_n150_canvas_window(struct n150_canvas *c, struct n150_scene *s,
    struct n150_box b, unsigned slot, bool top)
{
	int rc = __real_n150_canvas_window(c, s, b, slot, top);
	if (fault("producer_wait") && producer_waited && slot < 2)
		layer_held(c, s, c->frame[slot], rc);
	if (!rc)
		borrowed = true;
	return rc;
}

int __real_n150_canvas_poll(struct n150_canvas *);
int __wrap_n150_canvas_poll(struct n150_canvas *c)
{
	int rc = __real_n150_canvas_poll(c);
	if (fault("wait"))
		held(c, c->frame[c->slot], rc);
	if (fault("layer_wait") && wait_failed && c->scene)
		layer_held(c, c->scene, c->frame[c->slot], rc);
	return rc;
}
