// SPDX-License-Identifier: MIT
#include "blit.h"

struct plan {
	struct n150_box dst;
	int x, y;
	uint32_t rgb;
	enum n150_blit_kind kind;
};

/* Clip in destination space. Translate the source bounds into that
 * space too, so trimming the left or top never shifts the sampled image.
 * Widen before subtracting even for fully invisible inputs. */
static bool axis(int limit, int pos, int span, int clip, int extent,
    int source, bool copy, int *out, int *size, int *sample)
{
	int64_t lo = pos, hi = lo + span;
	int64_t end = (int64_t)clip + extent;
	int64_t offset = (int64_t)source - pos;
	if (lo < clip) lo = clip;
	if (hi > end) hi = end;
	if (lo < 0) lo = 0;
	if (hi > limit) hi = limit;
	if (copy) {
		if (lo < -offset) lo = -offset;
		if (hi > limit - offset) hi = limit - offset;
	}
	if (hi <= lo)
		return false;
	*out = (int)lo;
	*size = (int)(hi - lo);
	*sample = copy ? (int)(lo + offset) : source;
	return true;
}

static int clear(void *arg, struct n150_box box)
{
	(void)box;
	glClearBufferfv(GL_COLOR, 0, arg);
	return 0;
}

static int apply(struct n150_canvas *c, const struct plan *p)
{
	if (p->kind == N150_FILL)
		return n150_canvas_fill(c, p->dst, p->rgb);
	if (p->kind == N150_COPY) {
		struct n150_box src = {p->x, p->y, p->dst.w, p->dst.h};
		return n150_canvas_copy(c, src, p->dst.x, p->dst.y);
	}
	GLfloat color[] = {(p->rgb >> 16) / 255.f,
	    ((p->rgb >> 8) & 255) / 255.f, (p->rgb & 255) / 255.f, 1};
	return n150_scroll(c, p->dst, p->x, p->y, clear, color);
}

int n150_blit_batch(struct n150_canvas *c, uint64_t generation,
    const struct n150_blit *ops, unsigned count)
{
	struct plan list[N150_BLIT_MAX];
	unsigned used = 0;
	if (!c || !generation || c->generation != generation || !c->valid ||
	    c->phase != CANVAS_IDLE || c->scene || c->fence || !c->context ||
	    c->context != eglGetCurrentContext() || !c->display ||
	    c->display != eglGetCurrentDisplay() || !ops || !count || count > N150_BLIT_MAX)
		return N150_BLIT_INVALID;
	/* Validate the entire list before issuing its first GL command.
	 * A malformed suffix must never apply a prefix. */
	for (unsigned i = 0; i < count; ++i) {
		const struct n150_blit *op = ops + i;
		struct n150_box a = op->dst, b = op->clip;
		bool copy = op->kind == N150_COPY;
		if ((op->kind != N150_FILL && !copy && op->kind != N150_SCROLL) ||
		    a.w <= 0 || a.h <= 0 || b.w < 0 || b.h < 0 || op->rgb > 0xffffffu ||
		    (copy && op->rgb) || (op->kind == N150_FILL && (op->x || op->y)))
			return N150_BLIT_INVALID;
		struct plan *p = list + used;
		if (!axis(N150_W, a.x, a.w, b.x, b.w, op->x, copy,
		    &p->dst.x, &p->dst.w, &p->x) ||
		    !axis(N150_H, a.y, a.h, b.y, b.h, op->y, copy,
		    &p->dst.y, &p->dst.h, &p->y))
			continue;
		if ((copy && p->x == p->dst.x && p->y == p->dst.y) ||
		    (op->kind == N150_SCROLL && !op->x && !op->y))
			continue;
		p->kind = op->kind;
		p->rgb = op->rgb;
		++used;
	}
	for (unsigned i = 0; i < used; ++i)
		if (apply(c, &list[i])) {
			/* GL commands cannot be rolled back. Retain HOLD on a
			 * transport failure. Require a full repaint otherwise. */
			c->valid = false;
			return N150_BLIT_FAILED;
		}
	return used ? N150_BLIT_OK : N150_BLIT_EMPTY;
}
