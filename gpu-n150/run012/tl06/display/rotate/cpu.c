// SPDX-License-Identifier: MIT
// Linux CPU reference only, off-screen Mesa EGL, no native window or DRM FD.
#include "rotate.h"
#include "hostgl.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
extern void *eglGetPlatformDisplay(unsigned,void *,const intptr_t *);
extern unsigned eglInitialize(void *,int *,int *),eglBindAPI(unsigned);
extern unsigned eglChooseConfig(void *,const int *,void **,int,int *);
extern void *eglCreateContext(void *,void *,void *,const int *);
extern unsigned eglMakeCurrent(void *,void *,void *,void *),eglDestroyContext(void *,void *);
extern unsigned eglTerminate(void *);
extern void glGenTextures(int,unsigned *),glDeleteTextures(int,const unsigned *);
extern void glTexStorage2D(unsigned,int,unsigned,int,int);
extern void glTexSubImage2D(unsigned,int,int,int,int,int,unsigned,unsigned,const void *);
extern void glReadPixels(int,int,int,int,unsigned,unsigned,void *);
extern const unsigned char *glGetString(unsigned);
extern void glGetIntegerv(unsigned,int *);
enum { W=1920, H=1200 };
static uint32_t src[W*H], dst[H*W];

static uint32_t pixel(unsigned x, unsigned y)
{
	return (x + W*y) | ((uint32_t)((x^y) & 255) << 24);
}

int main(void)
{
	assert(getenv("LIBGL_ALWAYS_SOFTWARE") && !strcmp(getenv("LIBGL_ALWAYS_SOFTWARE"), "1"));
	assert(getenv("GALLIUM_DRIVER") && !strcmp(getenv("GALLIUM_DRIVER"), "llvmpipe"));
	void *d = eglGetPlatformDisplay(0x31DD, NULL, NULL); /* EGL_PLATFORM_SURFACELESS_MESA */
	int major, minor, count;
	assert(d && eglInitialize(d, &major, &minor));
	assert(eglBindAPI(0x30a0));  /* EGL_OPENGL_ES_API */
	const int attrs[] = {0x3033,1,0x3040,0x40,0x3038};
	const int version[] = {0x3098,3,0x30fb,1,0x3038};
	void *cfg;
	assert(eglChooseConfig(d, attrs, &cfg, 1, &count) && count == 1);
	void *ctx = eglCreateContext(d, cfg, NULL, version);
	assert(ctx && eglMakeCurrent(d,NULL,NULL,ctx));
	const char *renderer = (const char *)glGetString(0x1f01);
	assert(renderer && strstr(renderer, "llvmpipe"));
	printf("CPU-only EGL %d.%d, %s, %s\n",major,minor,renderer,glGetString(0x1f02));

	unsigned tex[2], fbo;
	glGenTextures(2,tex);
	for (int i=0; i<2; i++) {
		glBindTexture(GL_TEXTURE_2D,tex[i]);
		glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,i ? H : W,i ? W : H);
	}
	glGenFramebuffers(1, &fbo);
	struct n150_rotate pass = {0};
	assert(n150_rotate_init(&pass) == 0);
	assert(n150_rotate_init(&pass) != 0);
	assert(n150_rotate_draw(&pass,tex[0],tex[0],true,true) != 0);
	assert(n150_rotate_draw(&pass,tex[1],tex[0],true,true) != 0);
	glBindTexture(GL_TEXTURE_2D, tex[0]);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_SWIZZLE_R, GL_BLUE);
	assert(n150_rotate_draw(&pass,tex[0],tex[1],true,true) != 0);
	glBindTexture(GL_TEXTURE_2D, tex[0]);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_SWIZZLE_R, GL_RED);
	assert(glGetError() == GL_NO_ERROR);
	puts("PASS reject alias, swapped dimensions, swizzle, second initialization");
	for (int top=0; top<=1; top++) {
		for (int y=0;y<H;y++)
			for (int x=0;x<W;x++)
				src[y*W+x] = pixel(x,top ? y : H-1-y);
		glBindTexture(GL_TEXTURE_2D,tex[0]);
		glTexSubImage2D(GL_TEXTURE_2D,0,0,0,W,H,0x1908,0x1401,src);
		for (int otop=0;otop<=1;otop++) {
			assert(!n150_rotate_draw(&pass,tex[0],tex[1],top,otop));
			glBindFramebuffer(GL_FRAMEBUFFER, fbo);
			glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,
			    GL_TEXTURE_2D,tex[1],0);
			assert(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
			glReadPixels(0,0,H,W,0x1908,0x1401,dst);
			assert(!glGetError());
			for (int y=0;y<H;y++)
				for (int x=0;x<W;x++)
					assert(dst[(otop ? x : W-1-x)*H + H-1-y] == pixel(x,y));
			printf("desktop_top=%d output_top=%d exact RGBA8 %d/%d\n",
			    top,otop,W*H,W*H);
			glBindFramebuffer(GL_FRAMEBUFFER,0);
		}
	}
	n150_rotate_fini(&pass);
	n150_rotate_fini(&pass);
	glDeleteFramebuffers(1, &fbo);
	glDeleteTextures(2,tex);
	assert(!glGetError());
	assert(eglMakeCurrent(d,NULL,NULL,NULL));
	assert(eglDestroyContext(d,ctx) && eglTerminate(d));
}
