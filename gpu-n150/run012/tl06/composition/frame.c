// SPDX-License-Identifier: MIT
#include "composition.h"

enum { W = 1200, H = 1920 };

int n150_gl_fini(struct n150_frame *f)
{
	if (!f || f->phase != N150_FREE || f->fence ||
	    (f->context && f->context != eglGetCurrentContext()))
		return -1;
	glDeleteFramebuffers(1, &f->desktop_fb);
	glDeleteFramebuffers(1, &f->src_fb);
	glDeleteRenderbuffers(1, &f->src_rb);
	glDeleteTextures(1, &f->desktop);
	f->target = 0;
	f->desktop = f->desktop_fb = f->src_fb = f->src_rb = 0;
	glDeleteFramebuffers(1, &f->read_fb);
	glDeleteFramebuffers(1, &f->write_fb);
	glDeleteRenderbuffers(1, &f->rb);
	glDeleteTextures(1, &f->staging);
	f->read_fb = f->write_fb = f->rb = f->staging = 0;
	if (glGetError() != GL_NO_ERROR) {
		f->phase = N150_HOLD;
		return -1;
	}
	return 0;
}

int n150_gl_init(struct n150_frame *f, EGLImageKHR image)
{
	PFNGLEGLIMAGETARGETRENDERBUFFERSTORAGEOESPROC bind_image =
	    (PFNGLEGLIMAGETARGETRENDERBUFFERSTORAGEOESPROC)
	    eglGetProcAddress("glEGLImageTargetRenderbufferStorageOES");
	int w = 0, h = 0;
	if (!bind_image || !image || !f || !eglGetCurrentContext() ||
	    (f->context && f->context != eglGetCurrentContext()) || f->phase != N150_FREE ||
	    f->read_fb || f->write_fb || f->staging || f->rb || f->fence ||
	    glGetError() != GL_NO_ERROR)
		return -1;
	f->context = eglGetCurrentContext();
	f->target = image;
	glGenTextures(1, &f->staging);
	glBindTexture(GL_TEXTURE_2D, f->staging);
	glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, W, H);
	glBindTexture(GL_TEXTURE_2D, 0);
	glGenFramebuffers(1, &f->read_fb);
	glBindFramebuffer(GL_FRAMEBUFFER, f->read_fb);
	glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
	    GL_TEXTURE_2D, f->staging, 0);
	if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
		goto fail;
	glGenRenderbuffers(1, &f->rb);
	glBindRenderbuffer(GL_RENDERBUFFER, f->rb);
	bind_image(GL_RENDERBUFFER, image);
	glGetRenderbufferParameteriv(GL_RENDERBUFFER, GL_RENDERBUFFER_WIDTH, &w);
	glGetRenderbufferParameteriv(GL_RENDERBUFFER, GL_RENDERBUFFER_HEIGHT, &h);
	glBindRenderbuffer(GL_RENDERBUFFER, 0);
	glGenFramebuffers(1, &f->write_fb);
	glBindFramebuffer(GL_FRAMEBUFFER, f->write_fb);
	glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, f->rb);
	if (glGetError() != GL_NO_ERROR || !f->rb || !f->write_fb || !f->read_fb ||
	    !f->staging || w != W || h != H ||
	    glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
		goto fail;
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	return 0;
fail:
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	(void)n150_gl_fini(f);
	return -1;
}

static int finish_later(struct n150_frame *f, enum n150_phase next)
{
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	f->fence = glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE, 0);
	glFlush();
	if (!f->fence || glGetError() != GL_NO_ERROR)
		return -1; /* HOLD, even if a sync handle was allocated. */
	f->phase = next;
	return 0;
}

static int draw_texture(struct n150_frame *f, struct n150_rotate *pass,
    unsigned source, bool source_top, bool target_top)
{
	if (n150_rotate_draw(pass, source, f->staging, source_top, target_top))
		return -1;
	glBindFramebuffer(GL_READ_FRAMEBUFFER, f->read_fb);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, f->write_fb);
	if (glGetError() != GL_NO_ERROR)
		return -1;
	glBlitFramebuffer(0,0,W,H,0,0,W,H,GL_COLOR_BUFFER_BIT,GL_NEAREST);
	return finish_later(f, N150_RENDERING);
}

static bool can_draw(const struct n150_frame *f)
{
	return f && f->phase == N150_FREE && f->context == eglGetCurrentContext() &&
	    f->staging && f->read_fb && f->write_fb && !f->fence;
}

int n150_draw(struct n150_frame *f, struct n150_rotate *pass,
    unsigned source, bool source_top, bool target_top)
{
	if (!can_draw(f) || !pass || !pass->program || !pass->fbo ||
	    !source || source == f->staging)
		return -1;
	/* On error commands may already have reached the queue. */
	f->phase = N150_HOLD;
	return draw_texture(f, pass, source, source_top, target_top);
}

/* Producer and consumer contexts must share a GL object namespace.
 * Producer retains the EGLImage and GLsync and flushes before handoff.
 * A raw XSync fence, XID or DMA-BUF fd is NOT a GLsync. */
int n150_draw_image(struct n150_frame *f, struct n150_rotate *pass,
    EGLImageKHR image, GLsync producer_done, bool source_top, bool target_top)
{
	PFNGLEGLIMAGETARGETRENDERBUFFERSTORAGEOESPROC bind_image =
	    (PFNGLEGLIMAGETARGETRENDERBUFFERSTORAGEOESPROC)
	    eglGetProcAddress("glEGLImageTargetRenderbufferStorageOES");
	int w = 0, h = 0;
	if (!can_draw(f) || !pass || !pass->program || !pass->fbo ||
	    !bind_image || !image || image == f->target ||
	    !producer_done || !glIsSync(producer_done) || glGetError() != GL_NO_ERROR)
		return -1;
	f->phase = N150_HOLD;
	if (!f->desktop) {
		glGenTextures(1, &f->desktop);
		glBindTexture(GL_TEXTURE_2D, f->desktop);
		glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, H, W);
		glBindTexture(GL_TEXTURE_2D, 0);
		glGenFramebuffers(1, &f->desktop_fb);
		glBindFramebuffer(GL_FRAMEBUFFER, f->desktop_fb);
		glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
		    GL_TEXTURE_2D, f->desktop, 0);
		if (!f->desktop || !f->desktop_fb ||
		    glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
			return -1;
	}
	glWaitSync(producer_done, 0, GL_TIMEOUT_IGNORED);
	if (glGetError() != GL_NO_ERROR)
		return -1;
	glGenRenderbuffers(1, &f->src_rb);
	glBindRenderbuffer(GL_RENDERBUFFER, f->src_rb);
	bind_image(GL_RENDERBUFFER, image);
	glGetRenderbufferParameteriv(GL_RENDERBUFFER, GL_RENDERBUFFER_WIDTH, &w);
	glGetRenderbufferParameteriv(GL_RENDERBUFFER, GL_RENDERBUFFER_HEIGHT, &h);
	glBindRenderbuffer(GL_RENDERBUFFER, 0);
	glGenFramebuffers(1, &f->src_fb);
	glBindFramebuffer(GL_FRAMEBUFFER, f->src_fb);
	glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, f->src_rb);
	if (glGetError() != GL_NO_ERROR || !f->src_fb || !f->src_rb)
		return -1;
	if (w != H || h != W ||
	    glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) {
		/* A resize may race import. The producer wait has already been
		 * issued. Retire the input via its own fence, never present it. */
		(void)finish_later(f, N150_DISCARDING);
		return -1;
	}
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, f->desktop_fb);
	if (glGetError() != GL_NO_ERROR)
		return -1;
	glBlitFramebuffer(0,0,H,W,0,0,H,W,GL_COLOR_BUFFER_BIT,GL_NEAREST);
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	if (glGetError() != GL_NO_ERROR)
		return -1;
	return draw_texture(f, pass, f->desktop, source_top, target_top);
}

/* Never propagate a cancelled frame or send a GLsync to X. */
int n150_poll(struct n150_frame *f)
{
	if (!f || (f->phase != N150_RENDERING && f->phase != N150_DISCARDING) ||
	    !f->fence || !f->context ||
	    f->context != eglGetCurrentContext())
		return -1;
	bool drop = f->phase == N150_DISCARDING;
	unsigned result = glClientWaitSync(f->fence, 0, 0);
	unsigned error = glGetError();
	if (result == GL_TIMEOUT_EXPIRED && error == GL_NO_ERROR)
		return N150_PENDING;
	f->phase = N150_HOLD;
	if ((result != GL_CONDITION_SATISFIED && result != GL_ALREADY_SIGNALED) ||
	    error != GL_NO_ERROR)
		return -1;
	glDeleteFramebuffers(1, &f->src_fb);
	glDeleteRenderbuffers(1, &f->src_rb);
	f->src_fb = f->src_rb = 0;
	glDeleteSync(f->fence);
	f->fence = 0;
	if (glGetError() != GL_NO_ERROR)
		return -1;
	f->phase = drop ? N150_FREE : N150_READY;
	return drop ? N150_DROPPED : N150_COMPLETE;
}

/* X GenericEvent 35, Present IdleNotify 2. Compare the extension opcode
 * negotiated for this XCB connection. Reject synthetic and complete events. */
bool n150_idle(struct n150_frame *f, xcb_connection_t *conn, uint8_t present_opcode,
    const xcb_present_idle_notify_event_t *e)
{
	if (!f || f->phase != N150_PRESENT || !conn || conn != f->connection ||
	    !f->window || !f->serial || !f->pixmap || f->fence ||
	    !e || !present_opcode || e->response_type != 35 || e->length != 0 ||
	    e->extension != present_opcode || e->event_type != 2 || e->idle_fence ||
	    !e->event || e->event != f->selector || e->window != f->window ||
	    e->serial != f->serial || e->pixmap != f->pixmap)
		return false;
	f->phase = N150_FREE;
	return true;
}

/* Local cancellation cannot retire an X-owned pixmap. */
int n150_discard(struct n150_frame *f)
{
	if (f && (f->phase == N150_RENDERING || f->phase == N150_DISCARDING) &&
	    f->fence) {
		f->phase = N150_DISCARDING;
		return 1;
	}
	if (!f || f->phase != N150_READY || f->fence)
		return -1;
	f->phase = N150_FREE;
	return 0;
}
