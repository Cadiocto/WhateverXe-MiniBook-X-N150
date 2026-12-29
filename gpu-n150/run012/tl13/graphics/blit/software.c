// SPDX-License-Identifier: MIT
#include "probe.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef NDEBUG
#error Qualification requires assertions
#endif

/* Software context and EGLImage setup from tl11/desktop2/cpu.c. */
static void require(const char *variable, const char *value)
{
	const char *setting = getenv(variable);
	assert(setting && !strcmp(setting, value));
}

int main(void)
{
	require("LIBGL_ALWAYS_SOFTWARE", "1");
	require("GALLIUM_DRIVER", "llvmpipe");
	require("EGL_PLATFORM", "surfaceless");
	EGLDisplay d = eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA, NULL, NULL);
	EGLint major, minor, count;
	assert(d && eglInitialize(d, &major, &minor));
	assert(eglBindAPI(EGL_OPENGL_ES_API));
	const EGLint attrs[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT,
	    EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_NONE };
	const EGLint version[] = { EGL_CONTEXT_MAJOR_VERSION, 3,
	    EGL_CONTEXT_MINOR_VERSION, 1, EGL_NONE };
	EGLConfig cfg;
	assert(eglChooseConfig(d, attrs, &cfg, 1, &count) && count == 1);
	EGLContext ctx = eglCreateContext(d, cfg, EGL_NO_CONTEXT, version);
	assert(ctx && eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx));
	const char *renderer = (const char *)glGetString(GL_RENDERER);
	assert(renderer && strstr(renderer, "llvmpipe"));
	printf("CPU-only EGL %d.%d, %s, %s\n", major, minor, renderer, glGetString(GL_VERSION));

	struct n150_frame f[2] = {0};
	struct n150_canvas c = {0};
	GLuint tex[2];
	EGLImageKHR dest[2];
	PFNEGLCREATEIMAGEKHRPROC create =
	    (PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
	PFNEGLDESTROYIMAGEKHRPROC destroy =
	    (PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
	const EGLint keep[] = { EGL_IMAGE_PRESERVED_KHR, EGL_TRUE, EGL_NONE };
	assert(create && destroy);
	glGenTextures(2, tex);
	for (unsigned i = 0; i < 2; ++i) {
		glBindTexture(GL_TEXTURE_2D, tex[i]);
		glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, N150_H, N150_W);
		dest[i] = create(d, ctx, EGL_GL_TEXTURE_2D_KHR, (EGLClientBuffer)(uintptr_t)tex[i], keep);
		assert(dest[i] && !n150_gl_init(f+i, dest[i]));
	}
	assert(n150_canvas_init(&c, f, f) < 0);
	assert(!n150_canvas_init(&c, f, f+1));
	assert(n150_canvas_init(&c, f, f+1) < 0);
	n150_blit_qualify(&c);
	assert(!n150_canvas_fini(&c));
	for (int i = 0; i < 2; ++i) {
		assert(!n150_gl_fini(f+i));
		assert(destroy(d, dest[i]));
	}
	glDeleteTextures(2, tex);
	assert(glGetError() == GL_NO_ERROR);
	assert(eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT));
	assert(eglDestroyContext(d, ctx) && eglTerminate(d));
	puts("Software Mesa, two retained EGLImages, logical and rotated checks. No physical display or GPU.");
	return 0;
}
