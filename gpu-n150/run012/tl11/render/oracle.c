// SPDX-License-Identifier: MIT
/* Double precision ray / oriented-box reference. No GPU vertex, uniform
 * matrix, depth, material or shader result is used to infer visible faces. */
#include "oracle.h"
#include <math.h>
#include <string.h>

struct box {
	double center[3], half, color[3];
	double sx, cx, sy, cy;
};

struct hit {
	double distance;
	int face, object;
	bool overlap;
};

static void pose(struct box *b, double pitch, double yaw)
{
	b->sx = sin(pitch);
	b->cx = cos(pitch);
	b->sy = sin(yaw);
	b->cy = cos(yaw);
}

static void local(const struct box *b, const double p[3], double a[3])
{
	/* Apply inverse Y then inverse X. */
	const double z = b->sy*p[0] + b->cy*p[2];
	a[0] = b->cy*p[0] - b->sy*p[2];
	a[1] = b->cx*p[1] + b->sx*z;
	a[2] = b->cx*z - b->sx*p[1];
}

static bool intersect(const struct box *b, const double ray[3], double *distance, int *face)
{
	double origin[3], dir[3], lo = 1, hi = 16;
	const double eye[3] = { -b->center[0], -b->center[1], -b->center[2] };
	local(b, eye, origin);
	local(b, ray, dir);
	for (int axis = 0; axis < 3; axis++) {
		if (fabs(dir[axis]) < 1e-12) {
			if (fabs(origin[axis]) > b->half)
				return false;
			continue;
		}
		int sign = dir[axis] < 0 ? 1 : -1;
		double t0 = (sign*b->half - origin[axis]) / dir[axis];
		double t1 = (-sign*b->half - origin[axis]) / dir[axis];
		if (t0 > lo) {
			lo = t0;
			*face = sign * (axis + 1);
		}
		hi = fmin(t1, hi);
		if (hi < lo)
			return false;
	}
	*distance = lo;
	return true;
}

static struct hit trace(const struct box scene[2], double x, double y)
{
	struct hit h = { .distance = 16, .object = -1 };
	double ray[3] = { (x - 960)/1400, (y - 600)/1400, -1 };
	for (int i = 0; i < 2; i++) {
		int face = 0;
		double t;
		if (intersect(&scene[i], ray, &t, &face)) {
			h.overlap = h.object >= 0;
			if (t < h.distance) {
				h.distance = t;
				h.object = i;
				h.face = face;
			}
		}
	}
	return h;
}

static void unit(double v[3])
{
	double len = sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]);
	for (int i = 0; i < 3; i++)
		v[i] /= len;
}

static void shade(const struct box *b, int face, double x, double y, double out[3])
{
	double l[] = { -.2, .7, 1 }, v[] = { 960-x, 600-y, 1400 };
	double light[3], half[3];
	unit(l);
	unit(v);
	for (int i = 0; i < 3; i++)
		v[i] += l[i];
	unit(v);
	local(b, l, light);
	local(b, v, half);
	int sign = face > 0 ? 1 : -1;
	int axis = face * sign - 1;
	double diffuse = .25 + .65 * fmax(0, sign * light[axis]);
	double glint = .15 * pow(fmax(0, sign * half[axis]), 24);
	for (int i = 0; i < 3; i++)
		out[i] = 255 * fmin(1, b->color[i] * diffuse + glint);
}

static bool match(const GLubyte *pixel, const double rgb[3], int tolerance)
{
	for (int i = 0; i < 3; i++)
		if (fabs(pixel[i] - round(rgb[i])) > tolerance)
			return false;
	return pixel[3] == 255;
}

static void check_lighting(const struct n150_pixels *p, unsigned frame,
    struct n150_counts *c)
{
	struct box boxes[2] = {
		{ .center = {-.53,.10,-4.75}, .half = .93, .color = {.95,.34,.13} },
		{ .center = {.68,-.08,-6.8}, .half = 1.28, .color = {.08,.58,.91} }
	};
	double t = (frame % 64) * (2 * acos(-1.) / 64.);
	pose(&boxes[0], .34 + .2*sin(t), -.45 + t);
	pose(&boxes[1], -.31, .52 - t*.75);
	const int left = 360 + (frame%24)*17;
	for (int y = 7; y < SCENE_H; y += 12)
	for (int x = 7; x < SCENE_W; x += 12) {
		if (x < 212 && y < 142)
			continue; /* coverage triangle checked separately */
		struct hit h = trace(boxes, x+.5, y+.5);
		bool edge = false;
		/* Reject silhouette and face transitions around the sample. */
		for (unsigned j = 0; j < 4; j++) {
			struct hit a = trace(boxes, x+.5 + (j&1 ? 1 : -1),
			    y+.5 + (j&2 ? 1 : -1));
			edge |= a.object != h.object || a.face != h.face;
		}
		if (edge)
			continue;
		double rgb[] = {12, 20 + frame%40, 35};
		if (h.object >= 0) {
			if (h.object == 0)
				c->near++;
			else
				c->far++;
			if (h.overlap && h.object == 0)
				c->occluded++;
			shade(&boxes[h.object], h.face, x+.5, y+.5, rgb);
		} else {
			c->background++;
		}
		if (x >= left && x < left+900 && y >= 525 && y < 605) {
			double overlay[] = {.15, .94, .61};
			for (int i = 0; i < 3; i++)
				rgb[i] = (rgb[i] + 255 * overlay[i]) * .5;
			c->mixed += h.object >= 0;
		}
		c->bad_light += !match(p->rgba[y*SCENE_W+x], rgb, 3);
	}
}

/* Resolve the 160 by 80 right triangle analytically using the driver's
 * actual sample locations. Do not prescribe an Intel or llvmpipe pattern. */
static void check_msaa(const struct n150_scene *s, const struct n150_pixels *p,
    unsigned frame, struct n150_counts *c)
{
	for (unsigned i = 0; i < SCENE_SAMPLES; i++) {
		float x = s->samples[i][0], y = s->samples[i][1];
		if (!(x >= 0 && x < 1 && y >= 0 && y < 1))
			c->bad_coverage++;
		for (unsigned j = 0; j < i; j++)
			if (x == s->samples[j][0] && y == s->samples[j][1])
				c->bad_coverage++;
	}
	for (int y = 61; y < 139; y++)
	for (int x = 51; x < 209; x++) {
		bool tie = false;
		int n = 0;
		for (unsigned i = 0; i < SCENE_SAMPLES; i++) {
			double d = x + s->samples[i][0] + 2*(y + s->samples[i][1]) - 330;
			tie |= fabs(d) < 1e-5;
			n += d < 0;
		}
		if (tie)
			continue;
		double rgb[] = {12, 20 + frame%40, 35};
		for (int i = 0; i < 3; i++)
			rgb[i] += n*(255 - rgb[i])/SCENE_SAMPLES;
		c->fractional += n > 0 && n < SCENE_SAMPLES;
		c->bad_coverage += !match(p->rgba[y*SCENE_W+x], rgb, 1);
	}
}

int n150_verify_pixels(const struct n150_scene *s, unsigned frame, bool top,
    const struct n150_pixels *desktop, const struct n150_pixels *panel,
    struct n150_counts *c)
{
	if (!s || !desktop || !panel || !c || desktop == panel)
		return -1;
	*c = (struct n150_counts){0};
	check_lighting(desktop, frame, c);
	check_msaa(s, desktop, frame, c);
	for (int y = 0; y < SCENE_H; y++)
	for (int x = 0; x < SCENE_W; x++) {
		int row = top ? x : SCENE_W - 1 - x;
		c->bad_turn += memcmp(desktop->rgba[y*SCENE_W+x],
		    panel->rgba[row*SCENE_H+y], 4) != 0;
	}
	return c->bad_turn || c->bad_light || c->bad_coverage ||
	    c->near < 100 || c->far < 100 || c->background < 100 ||
	    c->fractional < 20 || c->occluded < 50 || c->mixed < 50 ? -1 : 0;
}
