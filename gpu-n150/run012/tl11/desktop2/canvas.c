// SPDX-License-Identifier: MIT
#include "canvas.h"

static const struct n150_box screen = {0, 0, N150_W, N150_H};

static bool current(const struct n150_canvas *c)
{
	return c && c->context && c->context == eglGetCurrentContext() &&
	    c->display == eglGetCurrentDisplay();
}

static bool free_target(const struct n150_frame *f)
{
	return f && f->phase == N150_FREE && !f->fence && f->target &&
	    f->rb && f->write_fb && f->read_fb && f->staging &&
	    f->context == eglGetCurrentContext();
}

/* A complete FBO does not identify its storage. A replaced attachment
 * can silently overwrite the other slot while X still owns its pixmap. */
static bool attached(const struct n150_frame *f)
{
	if (!glIsFramebuffer(f->write_fb) || !glIsRenderbuffer(f->rb))
		return false;
	GLint prev = 0, type = 0, object = 0;
	glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING, &prev);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, f->write_fb);
	glGetFramebufferAttachmentParameteriv(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
	    GL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE, &type);
	if (type == GL_RENDERBUFFER)
		glGetFramebufferAttachmentParameteriv(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
		    GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME, &object);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, (GLuint)prev);
	return glGetError() == GL_NO_ERROR && type == GL_RENDERBUFFER && (GLuint)object == f->rb;
}

static bool same_output(const struct n150_canvas *c, unsigned slot)
{
	const struct n150_frame *f = c->frame[slot];
	return f && f->target == c->image[slot] && f->write_fb == c->output_fb[slot] &&
	    f->rb == c->output_rb[slot] && f->bo == c->bo[slot];
}

static bool available(const struct n150_canvas *c, unsigned slot)
{
	return slot < 2 && same_output(c, slot) &&
	    free_target(c->frame[slot]) && attached(c->frame[slot]);
}

static bool drained(const struct n150_canvas *c)
{
	return current(c) && (c->phase == CANVAS_IDLE || c->phase == CANVAS_PAUSED) &&
	    !c->fence && !c->scene && available(c, 0) && available(c, 1);
}

static void invalidate(struct n150_dirty *d)
{
	d->count = 1;
	d->box[0] = screen;
}

static bool contains(struct n150_box outer, struct n150_box inner)
{
	return outer.x <= inner.x && outer.y <= inner.y &&
	    outer.x + outer.w >= inner.x + inner.w &&
	    outer.y + outer.h >= inner.y + inner.h;
}

/* Damage accumulates even while the server owns an output. Rotation is a
 * replacement operation, so overlapping boxes are harmless. Never drop a
 * rectangle to stay below the cap. */
static void add(struct n150_dirty *d, struct n150_box r)
{
	for (unsigned i = 0; i < d->count; ++i)
		if (contains(d->box[i], r))
			return;
	for (unsigned i = 0; i < d->count; )
		if (contains(r, d->box[i]))
			d->box[i] = d->box[--d->count];
		else
			++i;
	if (d->count == N150_DIRTY_MAX)
		invalidate(d);
	else
		d->box[d->count++] = r;
}

static int release(struct n150_canvas *c)
{
	c->phase = CANVAS_HOLD;
	n150_rotate_fini(&c->pass);
	glDeleteFramebuffers(2, c->fb);
	glDeleteTextures(2, c->tex);
	if (glGetError() != GL_NO_ERROR)
		return -1;
	*c = (struct n150_canvas){0};
	return 0;
}

int n150_canvas_fini(struct n150_canvas *c)
{
	return drained(c) ? release(c) : -1;
}

int n150_canvas_init(struct n150_canvas *c, struct n150_frame *a, struct n150_frame *b)
{
	if (!c || c->phase != CANVAS_EMPTY || c->context || !eglGetCurrentContext() ||
	    !free_target(a) || !free_target(b) || a->target == b->target ||
	    a->write_fb == b->write_fb || a->rb == b->rb || (a->bo && a->bo == b->bo) ||
	    glGetError() != GL_NO_ERROR || !attached(a) || !attached(b))
		return -1;
	c->context = eglGetCurrentContext();
	c->display = eglGetCurrentDisplay();
	c->frame[0] = a;
	c->frame[1] = b;
	for (int i = 0; i < 2; ++i) {
		c->image[i] = c->frame[i]->target;
		c->output_fb[i] = c->frame[i]->write_fb;
		c->output_rb[i] = c->frame[i]->rb;
		c->bo[i] = c->frame[i]->bo;
	}
	if (n150_rotate_init(&c->pass))
		goto fail;
	glGenTextures(2, c->tex);
	glGenFramebuffers(2, c->fb);
	for (int i = 0; i < 2; ++i) {
		if (!c->tex[i] || !c->fb[i])
			goto fail;
		glBindTexture(GL_TEXTURE_2D, c->tex[i]);
		glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, N150_W, N150_H);
		glBindFramebuffer(GL_FRAMEBUFFER, c->fb[i]);
		glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
		    GL_TEXTURE_2D, c->tex[i], 0);
		if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
			goto fail;
	}
	glBindTexture(GL_TEXTURE_2D, 0);
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	if (glGetError() != GL_NO_ERROR)
		goto fail;
	c->phase = CANVAS_PAUSED;
	return 0;
fail:
	(void)release(c);
	return -1;
}

int n150_canvas_mode(struct n150_canvas *c, uint64_t gen, int w, int h)
{
	if (!drained(c) || gen <= c->generation)
		return -1;
	c->generation = gen;
	c->valid = false;
	invalidate(&c->dirty[0]);
	invalidate(&c->dirty[1]);
	c->phase = w == N150_H && h == N150_W ? CANVAS_IDLE : CANVAS_PAUSED;
	return c->phase == CANVAS_PAUSED;
}

static int clamp(int64_t v, int bound)
{
	return v < 0 ? 0 : v >= bound ? bound - 1 : (int)v;
}

int n150_pointer(const struct n150_canvas *c, uint64_t gen, enum n150_motion kind,
    int x, int y, int *lx, int *ly)
{
	if (!c || !gen || c->generation != gen ||
	    (c->phase != CANVAS_IDLE && c->phase != CANVAS_BUSY) || !lx || !ly || lx == ly)
		return -1;
	switch (kind) {
	case N150_PANEL_PIXEL:
		if ((unsigned)x >= N150_H || (unsigned)y >= N150_W)
			return -1;
		*lx = y;
		*ly = N150_H - 1 - x;
		break;
	case N150_LOGICAL_PIXEL:
		if ((unsigned)x >= N150_W || (unsigned)y >= N150_H)
			return -1;
		*lx = x;
		*ly = y;
		break;
	case N150_LOGICAL_DELTA:
		if ((unsigned)*lx >= N150_W || (unsigned)*ly >= N150_H)
			return -1;
		*lx = clamp((int64_t)*lx + x, N150_W);
		*ly = clamp((int64_t)*ly + y, N150_H);
		break;
	default:
		return -1;
	}
	return 0;
}

static void target(GLuint fb)
{
	const GLenum color = GL_COLOR_ATTACHMENT0;
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, fb);
	glDrawBuffers(1, &color);
	glDisable(GL_SCISSOR_TEST);
	glDisable(GL_DITHER);
	glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
}

static int paint(struct n150_canvas *c, struct n150_box b, n150_painter fn, void *arg)
{
	target(c->fb[0]);
	glDisable(GL_RASTERIZER_DISCARD);
	glDisable(GL_CULL_FACE);
	glDisable(GL_BLEND);
	glDisable(GL_SAMPLE_COVERAGE);
	glDisable(GL_SAMPLE_ALPHA_TO_COVERAGE);
	glDisable(GL_SAMPLE_MASK);
	glViewport(0, 0, N150_W, N150_H);
	glEnable(GL_SCISSOR_TEST);
	glScissor(b.x, b.y, b.w, b.h);
	if (glGetError() != GL_NO_ERROR) {
		c->phase = CANVAS_HOLD;
		return -1;
	}
	return fn(arg, b);
}

static int finish(struct n150_canvas *c, struct n150_box r, int rc)
{
	glDisable(GL_SCISSOR_TEST);
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	if (glGetError() != GL_NO_ERROR || c->phase != CANVAS_PAINTING) {
		c->phase = CANVAS_HOLD;
		return -1;
	}
	c->phase = CANVAS_IDLE;
	c->valid = rc == 0;
	if (!c->valid)
		return -1;
	add(&c->dirty[0], r);
	add(&c->dirty[1], r);
	return 0;
}

int n150_paint(struct n150_canvas *c, struct n150_box r, n150_painter fn, void *arg)
{
	if (!current(c) || c->phase != CANVAS_IDLE || !fn ||
	    !n150_valid_damage(&r, 1) || (!c->valid && !contains(r, screen)))
		return -1;
	c->phase = CANVAS_PAINTING;
	return finish(c, r, paint(c, r, fn, arg));
}

static int copy(GLuint read, GLuint write, int x, int y, int w, int h, int u, int v)
{
	target(write);
	glBindFramebuffer(GL_READ_FRAMEBUFFER, read);
	glReadBuffer(GL_COLOR_ATTACHMENT0);
	glBlitFramebuffer(x, y, x + w, y + h, u, v, u + w, v + h,
	    GL_COLOR_BUFFER_BIT, GL_NEAREST);
	return glGetError() == GL_NO_ERROR ? 0 : -1;
}

static int clear_box(void *arg, struct n150_box r)
{
	(void)r; /* n150_paint has already established the scissor. */
	glClearBufferfv(GL_COLOR, 0, arg);
	return 0;
}

int n150_canvas_fill(struct n150_canvas *c, struct n150_box r, uint32_t rgb)
{
	if (rgb > 0xffffffu)
		return -1;
	GLfloat color[] = {(rgb >> 16) / 255.f, ((rgb >> 8) & 255) / 255.f,
	    (rgb & 255) / 255.f, 1};
	return n150_paint(c, r, clear_box, color);
}

/* Never blit from and to the same image. Both operations are ordered by
 * the current GLES context and the eventual output fence covers them. */
static int move_box(struct n150_canvas *c, struct n150_box src, int x, int y)
{
	if (copy(c->fb[0], c->fb[1], src.x, src.y, src.w, src.h, 0, 0) ||
	    copy(c->fb[1], c->fb[0], 0, 0, src.w, src.h, x, y)) {
		c->phase = CANVAS_HOLD;
		return -1;
	}
	return 0;
}

int n150_canvas_copy(struct n150_canvas *c, struct n150_box src, int x, int y)
{
	struct n150_box dst = {x, y, src.w, src.h};
	if (!current(c) || c->phase != CANVAS_IDLE || !c->valid ||
	    !n150_valid_damage(&src, 1) || !n150_valid_damage(&dst, 1))
		return -1;
	if (src.x == x && src.y == y)
		return 0;
	c->phase = CANVAS_PAINTING;
	if (move_box(c, src, x, y))
		return -1;
	return finish(c, dst, 0);
}

int n150_scroll(struct n150_canvas *c, struct n150_box r, int dx, int dy,
    n150_painter fn, void *arg)
{
	if (!current(c) || c->phase != CANVAS_IDLE || !c->valid ||
	    !fn || !n150_valid_damage(&r, 1))
		return -1;
	if (!dx && !dy)
		return 0;
	/* Reject full displacement before negation, including INT_MIN. */
	if (dx <= -r.w || dx >= r.w || dy <= -r.h || dy >= r.h)
		return n150_paint(c, r, fn, arg);
	int ax = dx < 0 ? -dx : dx, ay = dy < 0 ? -dy : dy;
	int w = r.w - ax, h = r.h - ay;
	int x = dx > 0 ? r.x + dx : r.x, y = dy > 0 ? r.y + dy : r.y;
	c->phase = CANVAS_PAINTING;
	/* Blitting overlapping storage in place is undefined. Copy only the
	 * surviving area, with the old source and new destination disjoint. */
	if (move_box(c, (struct n150_box){x - dx, y - dy, w, h}, x, y))
		return -1;
	/* Horizontal strip spans full width. Vertical strip excludes its corner. */
	struct n150_box row = {r.x, dy > 0 ? r.y : y + h, r.w, ay};
	struct n150_box col = {dx > 0 ? r.x : x + w, y, ax, h};
	int rc = ay ? paint(c, row, fn, arg) : 0;
	if (ax && !rc)
		rc = paint(c, col, fn, arg);
	return finish(c, r, rc);
}

int n150_canvas_submit(struct n150_canvas *c, unsigned slot, bool top)
{
	if (!current(c) || c->phase != CANVAS_IDLE || !c->valid ||
	    !available(c, slot))
		return -1;
	struct n150_dirty *d = &c->dirty[slot];
	if (top != d->top)
		invalidate(d);
	if (!d->count)
		return 1;
	struct n150_frame *f = c->frame[slot];
	if (n150_draw_damage(f, &c->pass, c->tex[0], true, top, d->box, d->count)) {
		if (f->phase != N150_FREE)
			c->phase = CANVAS_HOLD;
		return -1;
	}
	c->slot = slot;
	c->fence = f->fence;
	c->phase = CANVAS_BUSY;
	d->top = top;
	return 0;
}

int n150_window_damage(struct n150_box r, struct n150_box *visible)
{
	/* Test bounds before addition or negation, including INT_MIN. */
	if (!visible || r.w <= 0 || r.h <= 0 || r.w > 16384 || r.h > 16384 ||
	    r.x <= -r.w || r.y <= -r.h || r.x >= N150_W || r.y >= N150_H)
		return -1;
	int x = r.x < 0 ? 0 : r.x, y = r.y < 0 ? 0 : r.y;
	int right = r.x + r.w, bottom = r.y + r.h;
	*visible = (struct n150_box){x, y,
	    (right > N150_W ? N150_W : right) - x, (bottom > N150_H ? N150_H : bottom) - y};
	return 0;
}

struct window {
	struct n150_scene *scene;
	struct n150_frame *frame;
	struct n150_box destination;
};

/* A texture and sync can be shared, the source FBO cannot. Attach after
 * the server-side wait in the consumer and let n150_poll retire src_fb. */
static int draw_window(void *arg, struct n150_box visible)
{
	const struct window *w = arg;
	/* Scissor is clipped by n150_paint. Keep the original blit mapping
	 * so the visible fragment never stretches to fill the clipped box. */
	(void)visible;
	struct n150_box b = w->destination;
	struct n150_frame *f = w->frame;
	glWaitSync(w->scene->ready, 0, GL_TIMEOUT_IGNORED);
	if (glGetError() != GL_NO_ERROR)
		return -1;
	glGenFramebuffers(1, &f->src_fb);
	if (!f->src_fb)
		return -1;
	glBindFramebuffer(GL_READ_FRAMEBUFFER, f->src_fb);
	glFramebufferTexture2D(GL_READ_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
	    GL_TEXTURE_2D, w->scene->texture, 0);
	glReadBuffer(GL_COLOR_ATTACHMENT0);
	if (glGetError() != GL_NO_ERROR ||
	    glCheckFramebufferStatus(GL_READ_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
		return -1;
	/* The 3D render target has row zero at the bottom, canvas at the top. */
	glBlitFramebuffer(0, SCENE_H, SCENE_W, 0, b.x, b.y, b.x + b.w, b.y + b.h,
	    GL_COLOR_BUFFER_BIT, GL_NEAREST);
	return glGetError() == GL_NO_ERROR ? 0 : -1;
}

int n150_canvas_window(struct n150_canvas *c, struct n150_scene *s,
    struct n150_box r, unsigned slot, bool top)
{
	struct n150_box visible;
	if (!current(c) || c->phase != CANVAS_IDLE || !c->valid || c->scene ||
	    n150_window_damage(r, &visible) || !available(c, slot) ||
	    c->frame[slot]->src_fb || c->frame[slot]->src_rb ||
	    !s || s->phase != SCENE_DRAWN || s->display != c->display ||
	    !s->producer || s->producer == c->context || s->loan || s->completion ||
	    !s->image || !s->texture || s->texture == c->tex[0] || s->texture == c->tex[1] ||
	    s->image == c->image[0] || s->image == c->image[1] ||
	    !s->ready || !glIsSync(s->ready) || !glIsTexture(s->texture) ||
	    glGetError() != GL_NO_ERROR)
		return -1;
	struct n150_frame *f = c->frame[slot];
	struct window w = {s, f, r};
	s->phase = SCENE_HOLD;
	if (n150_paint(c, visible, draw_window, &w) || n150_canvas_submit(c, slot, top)) {
		/* Even a rejected draw can follow an enqueued producer wait. */
		c->phase = CANVAS_HOLD;
		f->phase = N150_HOLD;
		return -1;
	}
	s->loan = f;
	s->completion = c->fence;
	s->phase = SCENE_LOAN;
	c->scene = s;
	return 0;
}

int n150_canvas_poll(struct n150_canvas *c)
{
	if (!current(c) || c->phase != CANVAS_BUSY)
		return -1;
	struct n150_frame *f = c->slot < 2 ? c->frame[c->slot] : NULL;
	if (!f || !c->fence || f->fence != c->fence || !same_output(c, c->slot) ||
	    (c->scene && (c->scene->loan != f || c->scene->completion != c->fence))) {
		if (c->scene)
			c->scene->phase = SCENE_HOLD;
		c->phase = CANVAS_HOLD;
		return -1;
	}
	int rc = c->scene ? n150_scene_poll(c->scene) : n150_poll(f);
	if (rc == N150_PENDING)
		return rc;
	if (rc != N150_COMPLETE && rc != N150_DROPPED) {
		c->phase = CANVAS_HOLD;
		return -1;
	}
	if (rc == N150_COMPLETE)
		c->dirty[c->slot].count = 0;
	else
		invalidate(&c->dirty[c->slot]);
	c->fence = NULL;
	c->scene = NULL;
	c->phase = CANVAS_IDLE;
	return rc;
}
