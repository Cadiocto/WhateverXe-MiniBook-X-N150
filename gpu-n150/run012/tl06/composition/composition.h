// SPDX-License-Identifier: MIT
#ifndef N150_COMPOSITION_H
#define N150_COMPOSITION_H
#include "../display/rotate/rotate.h"
#include <stdint.h>
#ifdef N150_HOST_ADAPTER
#include "../display/rotate/hostgl.h"
#include "host_abi.h"
#else
#include <GLES3/gl31.h>
#include <GLES2/gl2ext.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <gbm.h>
#include <xcb/dri3.h>
#include <xcb/present.h>
#endif

enum n150_phase { N150_FREE, N150_RENDERING, N150_READY, N150_PRESENT, N150_HOLD,
    N150_DISCARDING };
enum n150_poll_result { N150_PENDING = 0, N150_COMPLETE = 1, N150_DROPPED = 2 };
/* One serialized owner, one dedicated context, one distinct destination BO.
 * Keep context, source, BO, destination and X connection live while outstanding.
 * Zero initialize. A HOLD requires independent owner recovery. */
struct n150_frame {
	enum n150_phase phase;
	unsigned staging, read_fb, write_fb, rb;
	unsigned desktop, desktop_fb, src_fb, src_rb;
	GLsync fence;
	uint32_t selector, window, pixmap, serial;
	xcb_connection_t *connection;
	struct gbm_bo *bo;
	EGLDisplay display;
	EGLContext context;
	EGLImageKHR image, target;
};
/* On an error with phase DISCARDING keep the input until poll returns DROPPED. */
int n150_draw_image(struct n150_frame *, struct n150_rotate *, EGLImageKHR,
    GLsync producer_done, bool, bool);
int n150_draw(struct n150_frame *, struct n150_rotate *, unsigned, bool, bool);
/* Returns 0 if free, 1 if cancellation needs poll, -1 if disallowed. */
int n150_discard(struct n150_frame *);
/* -1 on failure. Only N150_COMPLETE authorizes a Present request. */
int n150_poll(struct n150_frame *);
bool n150_idle(struct n150_frame *, xcb_connection_t *, uint8_t present_opcode,
    const xcb_present_idle_notify_event_t *);
int n150_present(struct n150_frame *);
int n150_bind(struct n150_frame *, struct gbm_bo *, EGLDisplay,
    xcb_connection_t *, uint32_t window);
int n150_unbind(struct n150_frame *);
/* Internal renderbuffer bridge. Exposed for the surfaceless EGLImage test. */
int n150_gl_init(struct n150_frame *, EGLImageKHR);
int n150_gl_fini(struct n150_frame *);
#endif
