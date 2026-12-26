// SPDX-License-Identifier: MIT
#include "composition.h"
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

/* DRI3 v1.0 carries neither modifiers nor plane offsets. Do not silently
 * present an implicitly tiled BO as linear or truncate the legacy stride. */
static bool has(const char *extensions, const char *name)
{
	size_t n = strlen(name);
	if (!extensions)
		return false;
	for (const char *p = extensions; (p = strstr(p, name)) != NULL; p += n)
		if ((p == extensions || p[-1] == ' ') && (p[n] == ' ' || !p[n]))
			return true;
	return false;
}

enum request_result { N150_X_ACCEPTED, N150_X_REJECTED, N150_X_UNKNOWN };

/* A checked X protocol error is attributable to this exact request. A
 * transport failure can also occur after the server took ownership. */
static enum request_result checked(xcb_connection_t *c, xcb_void_cookie_t cookie)
{
	if (!cookie.sequence || xcb_connection_has_error(c))
		return N150_X_UNKNOWN;
	xcb_generic_error_t *e = xcb_request_check(c, cookie);
	enum request_result result = e ? N150_X_REJECTED : N150_X_ACCEPTED;
	free(e);
	return xcb_connection_has_error(c) ? N150_X_UNKNOWN : result;
}

static bool physical_window(xcb_connection_t *c, uint32_t window)
{
	xcb_generic_error_t *error = NULL;
	xcb_get_geometry_reply_t *g =
	    xcb_get_geometry_reply(c, xcb_get_geometry(c, window), &error);
	bool ok = !error && g && g->width == 1200 && g->height == 1920 &&
	    g->depth == 24 && !xcb_connection_has_error(c);
	free(error);
	free(g);
	return ok;
}

int n150_unbind(struct n150_frame *f)
{
	if (!f || f->phase != N150_FREE || !f->connection ||
	    f->display != eglGetCurrentDisplay() || f->context != eglGetCurrentContext())
		return -1;
	if (f->pixmap && checked(f->connection,
	    xcb_free_pixmap_checked(f->connection, f->pixmap)) != N150_X_ACCEPTED) {
		f->phase = N150_HOLD;
		return -1;
	}
	f->pixmap = 0;
	if (f->selector && checked(f->connection,
	    xcb_present_select_input_checked(f->connection, f->selector, f->window, 0)) != N150_X_ACCEPTED) {
		f->phase = N150_HOLD;
		return -1;
	}
	f->selector = 0;
	if (n150_gl_fini(f))
		return -1;
	if (f->image) {
		PFNEGLDESTROYIMAGEKHRPROC destroy = (PFNEGLDESTROYIMAGEKHRPROC)
		    eglGetProcAddress("eglDestroyImageKHR");
		if (!destroy || !destroy(f->display, f->image)) {
			f->phase = N150_HOLD;
			return -1;
		}
	}
	*f = (struct n150_frame){0};
	return 0;
}

/* Requires a physical 1200x1920 depth-24 window on the same device, no pending
 * consumers, and a distinct, exclusively owned BO of known linear layout. */
int n150_bind(struct n150_frame *f, struct gbm_bo *bo, EGLDisplay d,
    xcb_connection_t *c, uint32_t window)
{
	if (!f || f->phase != N150_FREE || f->connection || f->bo || f->image ||
	    f->staging || f->write_fb || f->read_fb || f->rb || f->fence ||
	    !bo || !c || !window || xcb_connection_has_error(c) ||
	    !d || d != eglGetCurrentDisplay() || !eglGetCurrentContext() ||
	    gbm_bo_get_width(bo) != 1200 || gbm_bo_get_height(bo) != 1920 ||
	    gbm_bo_get_format(bo) != GBM_FORMAT_XRGB8888 ||
	    gbm_bo_get_plane_count(bo) != 1 || gbm_bo_get_offset(bo,0) != 0 ||
	    gbm_bo_get_modifier(bo) != 0)
		return -1;
	uint32_t pitch = gbm_bo_get_stride(bo);
	if (pitch < 4800 || pitch > UINT16_MAX || (pitch & 3) || !physical_window(c, window))
		return -1;
	const char *ext = eglQueryString(d, EGL_EXTENSIONS);
	PFNEGLCREATEIMAGEKHRPROC create = (PFNEGLCREATEIMAGEKHRPROC)
	    eglGetProcAddress("eglCreateImageKHR");
	if (!create || !eglGetProcAddress("eglDestroyImageKHR") ||
	    !has(ext, "EGL_KHR_image_base") ||
	    !has(ext, "EGL_EXT_image_dma_buf_import") ||
	    !has(ext, "EGL_EXT_image_dma_buf_import_modifiers") ||
	    !has((const char *)glGetString(GL_EXTENSIONS), "GL_OES_EGL_image"))
		return -1;
	int fd = gbm_bo_get_fd(bo);
	if (fd < 0)
		return -1;
	/* EGL borrows this fd for the duration of image creation. */
	const EGLint attrs[] = {
		EGL_WIDTH, 1200, EGL_HEIGHT, 1920,
		EGL_LINUX_DRM_FOURCC_EXT, GBM_FORMAT_XRGB8888,
		EGL_DMA_BUF_PLANE0_FD_EXT, fd,
		EGL_DMA_BUF_PLANE0_OFFSET_EXT, 0,
		EGL_DMA_BUF_PLANE0_PITCH_EXT, (EGLint)pitch,
		EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT, 0,
		EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT, 0, EGL_NONE
	};
	EGLImageKHR img = create(d,EGL_NO_CONTEXT,EGL_LINUX_DMA_BUF_EXT,NULL,attrs);
	close(fd);
	if (!img)
		return -1;
	f->display = d;
	f->context = eglGetCurrentContext();
	f->image = img;
	f->window = window;
	f->connection = c;
	f->bo = bo;
	if (n150_gl_init(f, img))
		goto fail;
	/* Marco subscribes to CompleteNotify. Keep an independent selector
	 * for IdleNotify so that render completion cannot recycle a scanout. */
	uint32_t selector = xcb_generate_id(c);
	if (!selector || selector == UINT32_MAX)
		goto fail;
	f->phase = N150_HOLD;
	f->selector = selector;
	enum request_result rc = checked(c, xcb_present_select_input_checked(c,
	    selector, window, XCB_PRESENT_EVENT_MASK_IDLE_NOTIFY));
	if (rc == N150_X_UNKNOWN)
		return -1;
	f->phase = N150_FREE;
	if (rc == N150_X_REJECTED) {
		f->selector = 0;
		goto fail;
	}
	uint32_t id = xcb_generate_id(c);
	if (!id || id == UINT32_MAX)
		goto fail;
	fd = gbm_bo_get_fd(bo);
	if (fd < 0)
		goto fail;
	/* xcb takes the second fd. Never close it here, even on X errors. */
	f->pixmap = id;
	f->phase = N150_HOLD;
	rc = checked(c, xcb_dri3_pixmap_from_buffer_checked(c, id, window,
	    pitch * 1920, 1200, 1920, (uint16_t)pitch, 24, 32, fd));
	if (rc == N150_X_UNKNOWN)
		return -1;
	f->phase = N150_FREE;
	if (rc == N150_X_REJECTED) {
		f->pixmap = 0;
		goto fail;
	}
	return 0;
fail:
	(void)n150_unbind(f);
	return -1;
}

int n150_present(struct n150_frame *f)
{
	if (!f || f->phase != N150_READY || !f->connection || !f->selector ||
	    !f->window || !f->pixmap || f->serial == UINT32_MAX || f->fence)
		return -1;
	f->phase = N150_HOLD;
	/* CPU already observed the GL fence. Use no XSync wait fence.
	 * The server can retain this pixmap beyond CompleteNotify. */
	enum request_result rc = checked(f->connection, xcb_present_pixmap_checked(f->connection,
	    f->window, f->pixmap, ++f->serial, 0, 0, 0, 0, 0, 0, 0, 0,
	    0, 0, 0, 0, NULL));
	if (rc == N150_X_UNKNOWN)
		return -1;
	if (rc == N150_X_REJECTED) {
		/* Do not roll back the consumed serial. A local owner can now
		 * discard the completed frame without waiting for IdleNotify. */
		f->phase = N150_READY;
		return -1;
	}
	f->phase = N150_PRESENT;
	return 0;
}
