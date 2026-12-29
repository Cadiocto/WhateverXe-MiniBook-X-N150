/* SPDX-License-Identifier: MIT
 * Producer and consumer share a context only in this test. Reuse the same
 * consumer slot across a mix of full-size, incompatible and resized frames. */
static void expect_drop(struct n150_frame *f)
{
	assert(f->phase == N150_DISCARDING && f->src_fb && f->src_rb && f->fence);
	const struct timespec delay = {0, 1000000};
	for (int i = 0; i < 5000; ++i) {
		int status = n150_poll(f);
		if (status == N150_DROPPED) {
			assert(f->phase == N150_FREE && !f->fence && !f->src_fb && !f->src_rb);
			return;
		}
		assert(status == N150_PENDING);
		nanosleep(&delay, NULL);
	}
	abort();
}

static void source_formats(struct n150_rotate *pass)
{
	static const unsigned formats[] = {
		GL_RGBA8, 0x8d62 /* RGB565 */, 0x8c43 /* SRGB8_ALPHA8 */,
		0x8059 /* RGB10_A2 */, 0x881a /* RGBA16F */, GL_RGBA8, GL_RGB8
	};
	PFNEGLCREATEIMAGEKHRPROC create = (PFNEGLCREATEIMAGEKHRPROC)
	    eglGetProcAddress("eglCreateImageKHR");
	PFNEGLDESTROYIMAGEKHRPROC destroy = (PFNEGLDESTROYIMAGEKHRPROC)
	    eglGetProcAddress("eglDestroyImageKHR");
	const EGLint attrs[] = { EGL_IMAGE_PRESERVED_KHR, 1, EGL_NONE };
	EGLDisplay dpy = eglGetCurrentDisplay();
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
	glBindFramebuffer(GL_FRAMEBUFFER, 0);

	for (unsigned orientation = 0; orientation < 4; ++orientation) {
		for (unsigned k = 0; k < sizeof(formats)/sizeof(formats[0]); ++k) {
			unsigned input, fill;
			glGenTextures(1, &input);
			glBindTexture(GL_TEXTURE_2D, input);
			glTexStorage2D(GL_TEXTURE_2D, 1, formats[k], H - (k == 5), W);
			glBindTexture(GL_TEXTURE_2D, 0);
			glGenFramebuffers(1, &fill);
			glBindFramebuffer(GL_FRAMEBUFFER, fill);
			glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, input, 0);
			assert(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
			glClearColor(0, 1, 0, 1);
			glClear(GL_COLOR_BUFFER_BIT);
			glBindFramebuffer(GL_FRAMEBUFFER, check);
			glClearColor(102.0f/255, 68.0f/255, 34.0f/255, 1);
			glClear(GL_COLOR_BUFFER_BIT);
			glBindFramebuffer(GL_FRAMEBUFFER, 0);
			EGLImageKHR image = create(dpy, eglGetCurrentContext(), EGL_GL_TEXTURE_2D_KHR,
			    (void *)(uintptr_t)input, attrs);
			GLsync done = glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE, 0);
			glFlush();
			assert(done && image && !glGetError());
			int rc = n150_draw_image(&f, pass, image, done, orientation/2, orientation%2);
#ifdef PRIOR_SOURCE
			bool accept = k != 5;
#else
			bool accept = k == 0 || k == 6;
#endif
			if (accept) {
				assert(!rc);
				sync_frame(&f);
				assert(!n150_discard(&f));
			} else {
				assert(rc < 0);
				assert(n150_draw_image(&f, pass, image, done, false, false) < 0);
				expect_drop(&f);
			}
			assert(f.phase == N150_FREE && !f.fence && !f.src_fb && !f.src_rb);
			glBindFramebuffer(GL_FRAMEBUFFER, check);
			glReadPixels(0, 0, W, H, RGBA, U8, dst);
			glBindFramebuffer(GL_FRAMEBUFFER, 0);
			for (int j = 0; j < W * H; ++j)
				assert(dst[j] == (accept ? foreign : keep));
			glDeleteSync(done);
			assert(destroy(dpy, image));
			glDeleteFramebuffers(1, &fill);
			glDeleteTextures(1, &input);
			assert(!glGetError());
		}
	}
	assert(!n150_gl_fini(&f) && destroy(dpy, retained));
	glDeleteFramebuffers(1, &check);
	glDeleteTextures(1, &output);
	assert(!glGetError());
#ifdef PRIOR_SOURCE
	puts("PRIOR source: 16 incompatible imports reached READY and modified the destination.");
#else
	puts("FIXED source: 8 RGB8/RGBA8 imports, 20 fenced drops including 4 resizes, 46080000 untouched pixels.");
#endif
}
