// SPDX-License-Identifier: MIT
/* Private host process, no X11, GBM device or platform-default display. */
#include "oracle.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define CHECK(test) do { if (!(test)) { \
	fprintf(stderr, "%s:%d %s, EGL %#x GL %#x\n", __FILE__, __LINE__, \
	    #test, eglGetError(), glGetError()); exit(1); } } while (0)

static struct n150_pixels desktop, panel;

static int64_t now(void)
{
	struct timespec t;
	CHECK(clock_gettime(CLOCK_MONOTONIC, &t) == 0);
	return (int64_t)t.tv_sec*1000000000 + t.tv_nsec;
}

static void read_pixels(GLuint fbo, int w, int h, struct n150_pixels *pixels)
{
	glBindFramebuffer(GL_READ_FRAMEBUFFER, fbo);
	glReadBuffer(GL_COLOR_ATTACHMENT0);
	CHECK(glCheckFramebufferStatus(GL_READ_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
	glReadPixels(0, 0, w, h, GL_RGBA, GL_UNSIGNED_BYTE, pixels->rgba);
	glBindFramebuffer(GL_READ_FRAMEBUFFER, 0);
	CHECK(glGetError() == GL_NO_ERROR);
}

static void current(EGLDisplay d, EGLContext ctx)
{
	CHECK(eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx));
}

static int drain(struct n150_scene *s)
{
	const int64_t end = now() + 5000000000LL;
	const struct timespec delay = { .tv_nsec = 100000 };
	int rc;
	while ((rc = n150_scene_poll(s)) == N150_PENDING) {
		CHECK(now() < end);
		CHECK(nanosleep(&delay, NULL) == 0);
	}
	return rc;
}

static void check(const char *variable, const char *value)
{
	const char *actual = getenv(variable);
	CHECK(actual && !strcmp(actual, value));
}

int main(void)
{
	check("LIBGL_ALWAYS_SOFTWARE", "1");
	check("GALLIUM_DRIVER", "llvmpipe");
	check("EGL_PLATFORM", "surfaceless");
	EGLDisplay d = eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA, NULL, NULL);
	EGLint major, minor, count;
	CHECK(d && eglInitialize(d, &major, &minor));
	CHECK(eglBindAPI(EGL_OPENGL_ES_API));
	const EGLint attrs[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT,
	    EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_NONE };
	const EGLint version[] = { EGL_CONTEXT_MAJOR_VERSION, 3,
	    EGL_CONTEXT_MINOR_VERSION, 1, EGL_NONE };
	EGLConfig cfg;
	CHECK(eglChooseConfig(d, attrs, &cfg, 1, &count) && count == 1);
	EGLContext a = eglCreateContext(d, cfg, EGL_NO_CONTEXT, version);
	CHECK(a);
	EGLContext b = eglCreateContext(d, cfg, a, version);
	CHECK(b);
	current(d, a);
	const char *renderer = (const char *)glGetString(GL_RENDERER);
	CHECK(renderer && strstr(renderer, "llvmpipe"));
	printf("CPU-only EGL %d.%d, %s, %s\n", major, minor, renderer, glGetString(GL_VERSION));

	struct n150_scene scene = {0};
	struct n150_frame frame = {0};
	struct n150_rotate pass = {0};
	CHECK(n150_scene_draw(&scene, 0) < 0 && n150_scene_fini(&scene) < 0);
	CHECK(!n150_scene_init(&scene));
	CHECK(n150_scene_init(&scene) < 0);
	/* A different complete resolve target would leave the exported
	 * image stale, even if a fresh GL fence signalled successfully. */
	GLuint other;
	glGenTextures(1, &other);
	glBindTexture(GL_TEXTURE_2D, other);
	glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, SCENE_W, SCENE_H);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, scene.resolve);
	glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, other, 0);
	CHECK(glCheckFramebufferStatus(GL_DRAW_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
	CHECK(n150_scene_draw(&scene, 0) < 0 && !scene.ready && scene.phase == SCENE_IDLE);
	glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D,
	    scene.texture, 0);
	glDeleteTextures(1, &other);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, scene.multisample);
	glFramebufferRenderbuffer(GL_DRAW_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, 0);
	CHECK(glCheckFramebufferStatus(GL_DRAW_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
	CHECK(n150_scene_draw(&scene, 0) < 0 && !scene.ready && scene.phase == SCENE_IDLE);
	glFramebufferRenderbuffer(GL_DRAW_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, scene.depth);
	GLint active;
	glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING, &active);
	CHECK((GLuint)active == scene.multisample && glGetError() == GL_NO_ERROR);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
	puts("Rejected resolve redirection and detached depth before drawing");
	current(d, b);
	CHECK(n150_scene_draw(&scene, 0) < 0 && n150_scene_fini(&scene) < 0);
	CHECK(!n150_rotate_init(&pass));
	GLuint target;
	glGenTextures(1, &target);
	glBindTexture(GL_TEXTURE_2D, target);
	glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, SCENE_H, SCENE_W);
	PFNEGLCREATEIMAGEKHRPROC create =
	    (PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
	PFNEGLDESTROYIMAGEKHRPROC destroy =
	    (PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
	const EGLint keep[] = { EGL_IMAGE_PRESERVED_KHR, EGL_TRUE, EGL_NONE };
	CHECK(create && destroy);
	EGLImageKHR dest = create(d, b, EGL_GL_TEXTURE_2D_KHR, (EGLClientBuffer)(uintptr_t)target, keep);
	CHECK(dest && !n150_gl_init(&frame, dest));
	CHECK(n150_scene_submit(&scene, &frame, &pass, true) < 0);

	/* Swap complete, equally sized FBO attachments between frames.
	 * A consumer must not blit into a decoy or read an old texture. */
	GLuint decoy[3];
	glGenTextures(3, decoy);
	for (int i = 0; i < 3; i++) {
		glBindTexture(GL_TEXTURE_2D, decoy[i]);
		glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8,
		    i ? SCENE_H : SCENE_W, i ? SCENE_W : SCENE_H);
	}
	glBindTexture(GL_TEXTURE_2D, 0);
	/* Drop a real queued frame first. Keep both fences until the consumer
	 * acknowledges cancellation. Exercise the same objects on reuse. */
	for (int step = -1; step < 12; step++) {
		unsigned serial = step < 0 ? 99 : (unsigned)step * 5;
		bool top = step % 2 == 0;
		current(d, a);
		/* Reuse the producer after a pass with different raster state.
		 * These are legal settings, so a signaled fence alone is insufficient. */
		glEnable(GL_RASTERIZER_DISCARD);
		glEnable(GL_CULL_FACE);
		glCullFace(GL_FRONT_AND_BACK);
		glEnable(GL_SAMPLE_MASK);
		glSampleMaski(0, 0);
		glEnable(GL_SAMPLE_ALPHA_TO_COVERAGE);
		glEnable(GL_SAMPLE_COVERAGE);
		glSampleCoverage(0.0f, GL_FALSE);
		glBlendEquation(GL_FUNC_REVERSE_SUBTRACT);
		glDepthRangef(1, 0);
		CHECK(glGetError() == GL_NO_ERROR);
		int64_t start = now();
		CHECK(!n150_scene_draw(&scene, serial));
		CHECK(scene.ready && scene.phase == SCENE_DRAWN);
		CHECK(n150_scene_draw(&scene, serial) < 0 && n150_scene_fini(&scene) < 0);
		CHECK(n150_scene_submit(&scene, &frame, &pass, top) < 0);
		current(d, b);
		CHECK(n150_scene_submit(&scene, &frame, NULL, top) < 0);
		CHECK(scene.phase == SCENE_DRAWN && frame.phase == N150_FREE);
		if (step >= 0 && step < 3) {
			GLuint fb[] = {frame.desktop_fb, frame.read_fb, frame.write_fb};
			glBindFramebuffer(GL_DRAW_FRAMEBUFFER, fb[step]);
			glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
			    GL_TEXTURE_2D, decoy[step], 0);
			CHECK(glCheckFramebufferStatus(GL_DRAW_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
			glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
			CHECK(glGetError() == GL_NO_ERROR);
		}
		CHECK(!n150_scene_submit(&scene, &frame, &pass, top));
		CHECK(n150_scene_submit(&scene, &frame, &pass, top) < 0);
		CHECK(frame.phase == N150_RENDERING && scene.phase == SCENE_LOAN);
		if (step < 0) {
			CHECK(n150_discard(&frame) == 1);
			current(d, a);
			CHECK(n150_scene_poll(&scene) < 0 && n150_scene_fini(&scene) < 0);
			CHECK(n150_scene_draw(&scene, serial) < 0 && scene.ready);
			current(d, b);
			CHECK(drain(&scene) == N150_DROPPED);
			CHECK(frame.phase == N150_FREE && scene.phase == SCENE_IDLE && !scene.ready);
			continue;
		}
		CHECK(drain(&scene) == N150_COMPLETE);
		int64_t elapsed = now() - start;
		CHECK(frame.phase == N150_READY && scene.phase == SCENE_IDLE);
		CHECK(!scene.loan && !scene.ready && !scene.completion && !frame.fence);
		CHECK(n150_scene_poll(&scene) < 0);
		/* Read the actual destination texture independently. Reading
		 * through write_fb would also follow an erroneous redirection. */
		GLuint verify_fb;
		glGenFramebuffers(1, &verify_fb);
		glBindFramebuffer(GL_READ_FRAMEBUFFER, verify_fb);
		glFramebufferTexture2D(GL_READ_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, target, 0);
		read_pixels(verify_fb, SCENE_H, SCENE_W, &panel);
		glDeleteFramebuffers(1, &verify_fb);
		CHECK(!n150_discard(&frame));
		current(d, a);
		read_pixels(scene.resolve, SCENE_W, SCENE_H, &desktop);
		struct n150_counts c = {0};
		int result = n150_verify_pixels(&scene, serial, top, &desktop, &panel, &c);
		printf("frame=%u top=%d fence_us=%lld near=%u far=%u hidden=%u mixed=%u "
		    "fractional=%u bad_light=%u bad_msaa=%u bad_panel=%u\n",
		    serial, top, (long long)(elapsed/1000),
		    c.near, c.far, c.occluded, c.mixed, c.fractional,
		    c.bad_light, c.bad_coverage, c.bad_turn);
		if (result)
			return 2;
	}
	current(d, b);
	CHECK(!n150_gl_fini(&frame));
	n150_rotate_fini(&pass);
	CHECK(destroy(d, dest));
	glDeleteTextures(3, decoy);
	glDeleteTextures(1, &target);
	CHECK(glGetError() == GL_NO_ERROR);
	current(d, a);
	CHECK(!n150_scene_fini(&scene) && scene.phase == SCENE_EMPTY);
	CHECK(n150_scene_fini(&scene) < 0);
	current(d, EGL_NO_CONTEXT);
	CHECK(eglDestroyContext(d, b));
	CHECK(eglDestroyContext(d, a));
	CHECK(eglTerminate(d));
	puts("CPU-only scene, 4x MSAA, depth, alpha and TL11 rotate 12 frames verified");
	return 0;
}
