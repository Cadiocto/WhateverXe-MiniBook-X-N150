// SPDX-License-Identifier: MIT
/* Scalar oracle. No GL commands, canvas operations, rectangle clipping
 * helpers, move direction or damage tracking are shared with the renderer. */
#include "reference.h"
#include <string.h>

static struct rgba expected[N150_H][N150_W], snapshot[N150_H][N150_W];

void reference_seed(void)
{
	for (int y = 0; y < N150_H; ++y)
		for (int x = 0; x < N150_W; ++x)
			expected[y][x] = (struct rgba){x + y*13, y*7 - x,
			    (x >> 8)*16 + (y >> 8), 255};
}

static bool inside(struct n150_box box, int64_t x, int64_t y)
{
	return x >= box.x && x - box.x < box.w && y >= box.y && y - box.y < box.h;
}

static bool visible(const struct n150_blit *op, int64_t x, int64_t y)
{
	return inside(op->dst, x, y) && inside(op->clip, x, y);
}

void reference_apply(const struct n150_blit *op)
{
	struct rgba fill = {op->rgb >> 16, op->rgb >> 8, op->rgb, 255};
	if (op->kind != N150_FILL)
		memcpy(snapshot, expected, sizeof(expected));
	for (int y = 0; y < N150_H; ++y)
		for (int x = 0; x < N150_W; ++x) {
			if (!visible(op, x, y))
				continue;
			if (op->kind == N150_FILL) {
				expected[y][x] = fill;
				continue;
			}
			int64_t a = (int64_t)x - op->x, b = (int64_t)y - op->y;
			if (op->kind == N150_COPY) {
				a = (int64_t)x - op->dst.x + op->x;
				b = (int64_t)y - op->dst.y + op->y;
			}
			if (a >= 0 && a < N150_W && b >= 0 && b < N150_H &&
			    (op->kind == N150_COPY || visible(op, a, b)))
				expected[y][x] = snapshot[b][a];
			else if (op->kind == N150_SCROLL)
				expected[y][x] = fill;
		}
}

unsigned reference_errors(const struct rgba *actual, bool panel, bool top)
{
	unsigned errors = 0;
	for (int y = 0; y < N150_H; ++y)
		for (int x = 0; x < N150_W; ++x) {
			int index = panel ? (top ? x : N150_W-1-x)*N150_H + N150_H-1-y :
			    y*N150_W + x;
			errors += memcmp(actual+index, &expected[y][x], sizeof(*actual)) != 0;
		}
	return errors;
}
