// SPDX-License-Identifier: MIT
#include "rotate.h"
#ifdef N150_HOST_ADAPTER
#include "hostgl.h"
#else
#include <GLES3/gl31.h>
#endif

static const char vs[] =
    "#version 300 es\n"
    "void main() {\n"
    "  vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);\n"
    "  gl_Position = vec4(2.0 * p - 1.0, 0.0, 1.0);\n"
    "}\n";

static const char fs[] =
    "#version 300 es\n"
    "precision highp float;\n"
    "precision highp int;\n"
    "uniform highp sampler2D desktop;\n"
    "uniform ivec2 rowZeroTop;\n"
    "out vec4 color;\n"
    "void main() {\n"
    "  ivec2 p = ivec2(gl_FragCoord.xy);\n"
    "  ivec2 size = textureSize(desktop, 0);\n"
    "  int x = rowZeroTop.y == 1 ? p.y : size.x - 1 - p.y;\n"
    "  int y = rowZeroTop.x == 1 ? size.y - 1 - p.x : p.x;\n"
    "  color = texelFetch(desktop, ivec2(x, y), 0);\n"
    "}\n";

static unsigned compile_shader(unsigned type, const char *src)
{
	unsigned shader = glCreateShader(type);
	int ok = 0;
	if (!shader)
		return 0;
	glShaderSource(shader, 1, &src, 0);
	glCompileShader(shader);
	glGetShaderiv(shader, GL_COMPILE_STATUS, &ok);
	if (!ok) {
		glDeleteShader(shader);
		return 0;
	}
	return shader;
}

void n150_rotate_fini(struct n150_rotate *ctx)
{
	if (!ctx)
		return;
	if (ctx->fbo)
		glDeleteFramebuffers(1, &ctx->fbo);
	if (ctx->program)
		glDeleteProgram(ctx->program);
	*ctx = (struct n150_rotate){0};
}

int n150_rotate_init(struct n150_rotate *ctx)
{
	int linked = 0;
	if (!ctx || ctx->program || ctx->fbo || glGetError() != GL_NO_ERROR)
		return -1;
	unsigned vert = compile_shader(GL_VERTEX_SHADER, vs);
	unsigned frag = compile_shader(GL_FRAGMENT_SHADER, fs);
	if (vert && frag) {
		ctx->program = glCreateProgram();
		if (ctx->program) {
			glAttachShader(ctx->program, vert);
			glAttachShader(ctx->program, frag);
			glLinkProgram(ctx->program);
			glGetProgramiv(ctx->program, GL_LINK_STATUS, &linked);
		}
	}
	if (vert)
		glDeleteShader(vert);
	if (frag)
		glDeleteShader(frag);
	if (!linked)
		goto fail;
	glGenFramebuffers(1, &ctx->fbo);
	ctx->orientation = glGetUniformLocation(ctx->program, "rowZeroTop");
	if (!ctx->fbo || ctx->orientation < 0 || glGetError() != GL_NO_ERROR)
		goto fail;
	return 0;
fail:
	n150_rotate_fini(ctx);
	return -1;
}

/* An incomplete source sampler otherwise returns black without an error.
 * Require immutable level zero, a complete mip range and no swizzle.
 * The caller must also exclude aliases of the same external storage. */
static bool bind_texture(unsigned name, int width, int height)
{
	static const unsigned props[] = {
		GL_TEXTURE_IMMUTABLE_FORMAT, GL_TEXTURE_BASE_LEVEL,
		GL_TEXTURE_SWIZZLE_R, GL_TEXTURE_SWIZZLE_G,
		GL_TEXTURE_SWIZZLE_B, GL_TEXTURE_SWIZZLE_A
	};
	static const int expected[] = { GL_TRUE, 0, GL_RED, GL_GREEN, GL_BLUE, GL_ALPHA };
	int w = 0, h = 0, fmt = 0;
	if (!glIsTexture(name))
		return false;
	glBindTexture(GL_TEXTURE_2D, name);
	if (glGetError() != GL_NO_ERROR)
		return false;
	for (unsigned i = 0; i < sizeof(props)/sizeof(props[0]); ++i) {
		int value = -1;
		glGetTexParameteriv(GL_TEXTURE_2D, props[i], &value);
		if (glGetError() != GL_NO_ERROR || value != expected[i])
			return false;
	}
	glGetTexLevelParameteriv(GL_TEXTURE_2D, 0, GL_TEXTURE_WIDTH, &w);
	glGetTexLevelParameteriv(GL_TEXTURE_2D, 0, GL_TEXTURE_HEIGHT, &h);
	glGetTexLevelParameteriv(GL_TEXTURE_2D, 0, GL_TEXTURE_INTERNAL_FORMAT, &fmt);
	return glGetError() == GL_NO_ERROR && w == width && h == height && fmt == GL_RGBA8;
}

int n150_rotate_draw(struct n150_rotate *ctx, unsigned desktop, unsigned output,
    bool desktop_top, bool output_top)
{
	int result = -1;
	if (!ctx || !ctx->program || !ctx->fbo || !desktop || !output ||
	    desktop == output || glGetError() != GL_NO_ERROR)
		return -1;
	glActiveTexture(GL_TEXTURE0);
	glBindSampler(0, 0);
	if (!bind_texture(output, 1200, 1920) || !bind_texture(desktop, 1920, 1200)) {
		glBindTexture(GL_TEXTURE_2D, 0);
		return -1;
	}
	glBindFramebuffer(GL_FRAMEBUFFER, ctx->fbo);
	glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
	    GL_TEXTURE_2D, output, 0);
	if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
		goto done;
	glDisable(GL_DITHER);
	glUseProgram(ctx->program);
	glUniform2i(ctx->orientation, desktop_top, output_top);
	glViewport(0, 0, 1200, 1920);
	if (glGetError() == GL_NO_ERROR) {
		glDrawArrays(GL_TRIANGLES, 0, 3);
		result = 0;
	}
done:
	glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
	    GL_TEXTURE_2D, 0, 0);
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	glBindTexture(GL_TEXTURE_2D, 0);
	glUseProgram(0);
	return glGetError() == GL_NO_ERROR ? result : -1;
}
