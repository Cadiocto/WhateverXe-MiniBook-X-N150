// SPDX-License-Identifier: MIT
#ifndef N150_FBO_H
#define N150_FBO_H
#include "composition.h"

/* In GLES a different color buffer or even the absence of the depth
 * buffer can leave a framebuffer complete. Texture and renderbuffer
 * names belong to different namespaces. Keep the read binding intact. */
static inline bool n150_attachment(GLenum point, GLenum kind, GLuint id)
{
	GLint type = GL_NONE, object = 0, level = -1;
	glGetFramebufferAttachmentParameteriv(GL_DRAW_FRAMEBUFFER, point,
	    GL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE, &type);
	if ((GLenum)type != kind || !id)
		return false;
	glGetFramebufferAttachmentParameteriv(GL_DRAW_FRAMEBUFFER, point,
	    GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME, &object);
	if ((GLuint)object != id)
		return false;
	if (kind == GL_RENDERBUFFER)
		return glIsRenderbuffer(id);
	glGetFramebufferAttachmentParameteriv(GL_DRAW_FRAMEBUFFER, point,
	    GL_FRAMEBUFFER_ATTACHMENT_TEXTURE_LEVEL, &level);
	return kind == GL_TEXTURE && !level && glIsTexture(id);
}

static inline bool n150_fbo_matches(GLuint fb, GLenum kind, GLuint color, GLuint depth)
{
	if (!glIsFramebuffer(fb))
		return false;
	GLint prev = 0;
	glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING, &prev);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, fb);
	bool match = glCheckFramebufferStatus(GL_DRAW_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE &&
	    n150_attachment(GL_COLOR_ATTACHMENT0, kind, color) &&
	    (!depth || n150_attachment(GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, depth));
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, (GLuint)prev);
	return glGetError() == GL_NO_ERROR && match;
}
#endif
