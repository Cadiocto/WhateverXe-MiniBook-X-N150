// SPDX-License-Identifier: MIT
/* Link only into the deliberately faulty CPU executable. */
#include "scene.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool fault(const char *name)
{
	const char *v = getenv("SCENE_FAULT");
	return v && !strcmp(v, name);
}

void __real_glEnable(GLenum);
void __wrap_glEnable(GLenum cap)
{
	if ((cap == GL_DEPTH_TEST && fault("depth")) || (cap == GL_BLEND && fault("blend")))
		return;
	__real_glEnable(cap);
}

static EGLContext producer;
void __real_glDrawElements(GLenum, GLsizei, GLenum, const void *);
void __wrap_glDrawElements(GLenum mode, GLsizei count, GLenum type, const void *indices)
{
	producer = eglGetCurrentContext();
	if (!fault("mesh"))
		__real_glDrawElements(mode, count, type, indices);
}

void __real_glDrawArrays(GLenum, GLint, GLsizei);
void __wrap_glDrawArrays(GLenum mode, GLint first, GLsizei count)
{
	if (fault("coverage") && mode == GL_TRIANGLES && eglGetCurrentContext() == producer)
		return;
	__real_glDrawArrays(mode, first, count);
}

void __real_glUniform2i(GLint, GLint, GLint);
void __wrap_glUniform2i(GLint location, GLint x, GLint y)
{
	__real_glUniform2i(location, x, fault("turn") ? !y : y);
}

void __real_glBlitFramebuffer(GLint, GLint, GLint, GLint, GLint, GLint, GLint, GLint,
    GLbitfield, GLenum);
void __wrap_glBlitFramebuffer(GLint x0, GLint y0, GLint x1, GLint y1,
    GLint x2, GLint y2, GLint x3, GLint y3, GLbitfield mask, GLenum filter)
{
	static int resolved;
	if (fault("stale") && eglGetCurrentContext() == producer && resolved++)
		return; /* re-use the cancelled frame */
	__real_glBlitFramebuffer(x0,y0,x1,y1,x2,y2,x3,y3,mask,filter);
}

/* No independent owner in the CPU runner. Stop the process with the
 * ambiguous resources still held. Exit 3 requires the exact HOLD state. */
static void held(bool ok)
{
	if (ok)
		puts("HOLD verified");
	exit(ok ? 3 : 4);
}

GLsync __real_glFenceSync(GLenum, GLbitfield);
GLsync __wrap_glFenceSync(GLenum target, GLbitfield flags)
{
	if (fault(eglGetCurrentContext() == producer ? "draw_sync" : "submit_sync"))
		return NULL;
	return __real_glFenceSync(target, flags);
}

GLenum __real_glClientWaitSync(GLsync, GLbitfield, GLuint64);
GLenum __wrap_glClientWaitSync(GLsync sync, GLbitfield flags, GLuint64 timeout)
{
	if (fault("wait"))
		return GL_WAIT_FAILED;
	return __real_glClientWaitSync(sync, flags, timeout);
}

int __real_n150_scene_draw(struct n150_scene *, unsigned);
int __wrap_n150_scene_draw(struct n150_scene *s, unsigned serial)
{
	int result = __real_n150_scene_draw(s, serial);
	if (fault("draw_sync") && producer)
		held(result < 0 && s->phase == SCENE_HOLD && s->texture && s->image &&
		    !s->ready && n150_scene_fini(s) < 0 && __real_n150_scene_draw(s, 1) < 0);
	return result;
}

int __real_n150_scene_submit(struct n150_scene *, struct n150_frame *,
    struct n150_rotate *, bool);
int __wrap_n150_scene_submit(struct n150_scene *s, struct n150_frame *f,
    struct n150_rotate *p, bool top)
{
	int result = __real_n150_scene_submit(s, f, p, top);
	if (fault("submit_sync") && producer && p && eglGetCurrentContext() != producer)
		held(result < 0 && s->phase == SCENE_HOLD && s->image && s->ready &&
		    f->phase == N150_HOLD && n150_gl_fini(f) < 0 && n150_discard(f) < 0);
	return result;
}

int __real_n150_scene_poll(struct n150_scene *);
int __wrap_n150_scene_poll(struct n150_scene *s)
{
	int result = __real_n150_scene_poll(s);
	if (fault("wait") && eglGetCurrentContext() != producer)
		held(result < 0 && s->phase == SCENE_HOLD && s->image && s->ready &&
		    s->loan && s->loan->phase == N150_HOLD &&
		    s->completion && s->loan->fence == s->completion &&
		    n150_gl_fini(s->loan) < 0 && n150_discard(s->loan) < 0);
	return result;
}
