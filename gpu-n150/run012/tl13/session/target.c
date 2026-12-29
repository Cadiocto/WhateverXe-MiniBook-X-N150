// SPDX-License-Identifier: MIT
/* User-space compositor regression in a private surfaceless EGL context. */
#include "composition.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
extern void *eglGetPlatformDisplay(unsigned,void *,const intptr_t *);
extern unsigned eglInitialize(void *,int *,int *),eglBindAPI(unsigned);
extern unsigned eglChooseConfig(void *,const int *,void **,int,int *);
extern void *eglCreateContext(void *,void *,void *,const int *);
extern unsigned eglMakeCurrent(void *,void *,void *,void *),eglDestroyContext(void *,void *);
extern unsigned eglTerminate(void *);
extern void glTexSubImage2D(unsigned,int,int,int,int,int,unsigned,unsigned,const void *);
extern void glReadPixels(int,int,int,int,unsigned,unsigned,void *);
extern void glRenderbufferStorage(unsigned,unsigned,int,int);
extern void glClearColor(float,float,float,float),glClear(unsigned);
enum { W = 1200, H = 1920, RGBA = 0x1908, U8 = 0x1401,
    EGL_GL_TEXTURE_2D_KHR = 0x30b1, EGL_IMAGE_PRESERVED_KHR = 0x30d2 };
static uint32_t src[W*H], dst[W*H];
static const uint32_t keep = 0xff224466, foreign = 0xff00ff00;

static unsigned texture(int w, int h, const uint32_t *pixels)
{
	unsigned tex;
	glGenTextures(1, &tex);
	glBindTexture(GL_TEXTURE_2D, tex);
	glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, w, h);
	glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, w, h, RGBA, U8, pixels);
	glBindTexture(GL_TEXTURE_2D, 0);
	assert(glGetError() == GL_NO_ERROR);
	return tex;
}

#ifndef PRIOR
/* In particular, accepting every unsized RGB(A) would allow 565, sRGB
 * and 10-bit targets from the same import API. */
static void import_layout(unsigned format, bool expected)
{
	EGLDisplay dpy = eglGetCurrentDisplay();
	const EGLint attrs[] = { EGL_IMAGE_PRESERVED_KHR, 1, EGL_NONE };
	PFNEGLCREATEIMAGEKHRPROC create = (PFNEGLCREATEIMAGEKHRPROC)
	    eglGetProcAddress("eglCreateImageKHR");
	PFNEGLDESTROYIMAGEKHRPROC destroy = (PFNEGLDESTROYIMAGEKHRPROC)
	    eglGetProcAddress("eglDestroyImageKHR");
	assert(create && destroy);
	unsigned texture;
	glGenTextures(1, &texture);
	glBindTexture(GL_TEXTURE_2D, texture);
	glTexStorage2D(GL_TEXTURE_2D, 1, format, W, H);
	glBindTexture(GL_TEXTURE_2D, 0);
	assert(glGetError() == GL_NO_ERROR);
	EGLImageKHR retained = create(dpy, eglGetCurrentContext(), EGL_GL_TEXTURE_2D_KHR,
	    (void *)(uintptr_t)texture, attrs);
	struct n150_frame f = {0};
	assert(retained);
	int rc = n150_gl_init(&f, retained);
	assert(expected ? !rc : rc < 0);
	assert(f.phase == N150_FREE && !f.fence);
	if (expected)
		assert(!n150_gl_fini(&f));
	assert(!f.target && !f.staging && !f.rb && !f.read_fb && !f.write_fb);
	assert(destroy(dpy, retained));
	glDeleteTextures(1, &texture);
	assert(glGetError() == GL_NO_ERROR);
}
#endif

static void sync_frame(struct n150_frame *frame)
{
	assert(frame->phase == N150_RENDERING);
	struct timespec delay = {0, 1000000};
	for (int i = 0; i < 5000; ++i) {
		int status = n150_poll(frame);
		if (status == N150_COMPLETE) {
			assert(frame->phase == N150_READY && !frame->fence);
			return;
		}
		assert(status == N150_PENDING);
		nanosleep(&delay, NULL);
	}
	abort();
}

#ifndef PRIOR
#include "source.inc"
#endif

static void trial(struct n150_rotate *pass, unsigned source, unsigned mode, int top, int flipped)
{
	EGLDisplay dpy = eglGetCurrentDisplay();
	const EGLint attrs[] = { EGL_IMAGE_PRESERVED_KHR, 1, EGL_NONE };
	PFNEGLCREATEIMAGEKHRPROC create = (PFNEGLCREATEIMAGEKHRPROC)
	    eglGetProcAddress("eglCreateImageKHR");
	PFNEGLDESTROYIMAGEKHRPROC destroy = (PFNEGLDESTROYIMAGEKHRPROC)
	    eglGetProcAddress("eglDestroyImageKHR");
	assert(create && destroy);
	for (int i = 0; i < W * H; ++i)
		dst[i] = keep;
	unsigned output = texture(W, H, dst);
	EGLImageKHR retained = create(dpy, eglGetCurrentContext(), EGL_GL_TEXTURE_2D_KHR,
	    (void *)(uintptr_t)output, attrs);
	struct n150_frame f = {0};
	assert(retained && !n150_gl_init(&f, retained));
	unsigned check;
	glGenFramebuffers(1, &check);
	glBindFramebuffer(GL_FRAMEBUFFER, check);
	glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, output, 0);
	assert(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
	unsigned other = 0;
	if (mode > 0) {
		/* A different attachment or new storage on the same name. Both
		 * still have the expected format, dimensions and sample count. */
		glBindFramebuffer(GL_FRAMEBUFFER, f.write_fb);
		if (mode == 1) {
			glGenRenderbuffers(1, &other);
			glBindRenderbuffer(GL_RENDERBUFFER, other);
			glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, other);
		} else {
			glBindRenderbuffer(GL_RENDERBUFFER, f.rb);
		}
		glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA8, W, H);
		assert(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
		glClearColor(0, 1, 0, 1);
		glClear(GL_COLOR_BUFFER_BIT);
		glBindRenderbuffer(GL_RENDERBUFFER, 0);
	}
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	assert(glGetError() == GL_NO_ERROR);
	const struct n150_box b = {17, 47, 351, 223};
#ifdef PRIOR
	if (!mode) {
		assert(n150_rotate_damage(pass, source, f.write_fb, top, flipped, &b, 1) < 0);
		assert(!n150_gl_fini(&f) && destroy(dpy, retained));
		glDeleteFramebuffers(1, &check);
		glDeleteTextures(1, &output);
		return;
	}
#endif
	if (mode == 3)
		assert(!n150_draw(&f, pass, source, top, flipped));
	else
		assert(!n150_draw_damage(&f, pass, source, top, flipped, &b, 1));
	sync_frame(&f);
	glBindFramebuffer(GL_FRAMEBUFFER, check);
	glReadPixels(0,0,W,H,RGBA,U8,dst);
	assert(glGetError() == GL_NO_ERROR);
	int different = 0;
	for (int y = 0; y < H; ++y)
		for (int x = 0; x < W; ++x) {
			int sx = flipped ? y : H - y - 1, sy = W - x - 1;
			bool updated = mode == 3 || (sx >= b.x && sx < b.x+b.w &&
			    sy >= b.y && sy < b.y+b.h);
			uint32_t expected = updated ? src[(top ? sy : W-1-sy)*H+sx] : keep;
			different += dst[y*W+x] != expected;
		}
#ifdef PRIOR
	assert(different == (mode == 3 ? W*H : mode ? b.w*b.h : 0));
#else
	assert(!different);
#endif
	if (other) {
		glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, other);
		glReadPixels(0,0,W,H,RGBA,U8,dst);
		int touched = 0;
		for (int i = 0; i < W * H; ++i)
			touched += dst[i] != foreign;
#ifdef PRIOR
		assert(touched == b.w*b.h);
#else
		assert(!touched);
#endif
	}
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	glDeleteFramebuffers(1, &check);
	glDeleteRenderbuffers(1, &other);
	assert(!n150_discard(&f) && !n150_gl_fini(&f));
	assert(destroy(dpy, retained));
	glDeleteTextures(1, &output);
	assert(glGetError() == GL_NO_ERROR);
}

int main(void)
{
	assert(getenv("LIBGL_ALWAYS_SOFTWARE") && !strcmp(getenv("LIBGL_ALWAYS_SOFTWARE"), "1"));
	assert(getenv("GALLIUM_DRIVER") && !strcmp(getenv("GALLIUM_DRIVER"), "llvmpipe"));
	void *d = eglGetPlatformDisplay(0x31DD, NULL, NULL);
	int major, minor, count;
	assert(d && eglInitialize(d, &major, &minor) && eglBindAPI(0x30a0));
	const int attrs[] = {0x3033,1,0x3040,0x40,0x3038};
	const int version[] = {0x3098,3,0x30fb,1,0x3038};
	void *cfg;
	assert(eglChooseConfig(d, attrs, &cfg, 1, &count) && count == 1);
	void *ctx = eglCreateContext(d, cfg, NULL, version);
	assert(ctx && eglMakeCurrent(d, NULL, NULL, ctx));
	const char *renderer = (const char *)glGetString(0x1f01);
	assert(renderer && strstr(renderer, "llvmpipe"));
	for (unsigned i = 0; i < W * H; ++i)
		src[i] = 0xff800000u | i;
	unsigned source = texture(H, W, src);
#ifndef PRIOR
	import_layout(GL_RGB8, true);
	import_layout(GL_RGBA8, true);
	import_layout(0x8d62, false); /* RGB565 */
	import_layout(0x8c43, false); /* SRGB8_ALPHA8 */
	import_layout(0x8059, false); /* RGB10_A2 */
	import_layout(0x881a, false); /* RGBA16F */
	puts("EGLImage accepted RGB8, RGBA8. Refused RGB565, sRGB8_ALPHA8, RGB10_A2, RGBA16F.");
#endif
	struct n150_rotate pass = {0};
	assert(!n150_rotate_init(&pass));
	for (unsigned i = 0; i < 4; ++i)
		for (unsigned m = 0; m < 4; ++m)
			trial(&pass, source, m, i/2, i%2);
#ifndef PRIOR
	source_formats(&pass);
#endif
	n150_rotate_fini(&pass);
	glDeleteTextures(1, &source);
	assert(!glGetError());
	assert(eglMakeCurrent(d, NULL, NULL, NULL));
	assert(eglDestroyContext(d, ctx) && eglTerminate(d));
#ifdef PRIOR
	puts("PRIOR 4 valid EGLImage frames rejected. 12 false READY, including 4 writes to another renderbuffer.");
#else
	puts("FIXED 16 correct EGLImage frames, 36864000 target pixels, 9216000 untouched guard pixels.");
#endif
	return 0;
}
