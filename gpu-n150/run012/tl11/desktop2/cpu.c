// SPDX-License-Identifier: MIT
/* User-space software test. No DRM fd or connection to a display server. */
#include "canvas.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define CHECK(test) do { if (!(test)) { \
	fprintf(stderr, "%s:%d %s, EGL %#x GL %#x\n", __FILE__, __LINE__, \
	    #test, eglGetError(), glGetError()); exit(1); } } while (0)

static const struct n150_box full = {0, 0, N150_W, N150_H};
static const struct n150_box pane = {251, 179, 1287, 723};

static const char vertex[] =
    "#version 310 es\n"
    "void main(){ vec2 p=vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);"
    "gl_Position=vec4(2.0*p-1.0,0.0,1.0); }\n";
static const char fragment[] =
    "#version 310 es\n"
    "precision highp float; precision highp int;\n"
    "uniform ivec4 panel, win; uniform ivec2 hot; uniform uvec2 scroll;\n"
    "out vec4 rgba;\n"
    "bool inside(ivec2 p,ivec4 b){return all(greaterThanEqual(p,b.xy)) &&"
    " all(lessThan(p,b.xy+b.zw));}\n"
    "void main(){ ivec2 p=ivec2(gl_FragCoord.xy); uvec2 t=uvec2(p);\n"
    "if(inside(p,panel)) t+=scroll;\n"
    "uvec3 c=uvec3(t.x+3u*t.y, t.y^(t.x>>3u), t.x*17u+t.y*31u)&255u;\n"
    "if(inside(p,win)) c=p.y-win.y<19 ? uvec3(198,107,93):uvec3(32,59,103);\n"
    "ivec2 d=abs(p-hot); if((d.x==0 && d.y<7)||(d.y==0 && d.x<9))"
    " c=uvec3(255,255,255);\n"
    "rgba=vec4(vec3(c),255.0)/255.0; }\n";

struct content {
	GLuint program;
	uint32_t u, v;
	struct n150_box win, scene;
	int x, y;
	unsigned area, calls;
	struct n150_box last[2];
};

static uint8_t panel[N150_W * N150_H][4], resolved[SCENE_W * SCENE_H][4];
static uint64_t checked, repainted, moved;
static int64_t delay[128];
static unsigned frames;

static int64_t now(clockid_t id)
{
	struct timespec t;
	CHECK(clock_gettime(id, &t) == 0);
	return (int64_t)t.tv_sec*1000000000 + t.tv_nsec;
}

static int order(const void *p, const void *q)
{
	int64_t a = *(const int64_t *)p, b = *(const int64_t *)q;
	return (a > b) - (a < b);
}

static GLuint compile(GLenum type, const char *src)
{
	GLuint shader = glCreateShader(type);
	CHECK(shader);
	glShaderSource(shader, 1, &src, NULL);
	glCompileShader(shader);
	GLint ok;
	glGetShaderiv(shader, GL_COMPILE_STATUS, &ok);
	if (!ok) {
		char log[1024] = {0};
		glGetShaderInfoLog(shader, sizeof(log), NULL, log);
		fprintf(stderr, "%s\n", log);
		exit(1);
	}
	return shader;
}

static GLuint build(void)
{
	GLuint vs = compile(GL_VERTEX_SHADER, vertex), fs = compile(GL_FRAGMENT_SHADER, fragment);
	GLuint p = glCreateProgram();
	CHECK(p);
	glAttachShader(p, vs);
	glAttachShader(p, fs);
	glLinkProgram(p);
	GLint ok;
	glGetProgramiv(p, GL_LINK_STATUS, &ok);
	CHECK(ok);
	glDeleteShader(vs);
	glDeleteShader(fs);
	return p;
}

static int paint(void *arg, struct n150_box b)
{
	struct content *s = arg;
	CHECK(n150_valid_damage(&b, 1));
	GLint box[4];
	glGetIntegerv(GL_SCISSOR_BOX, box);
	CHECK(glIsEnabled(GL_SCISSOR_TEST) && box[0] == b.x && box[1] == b.y &&
	    box[2] == b.w && box[3] == b.h);
	glUseProgram(s->program);
	glUniform4i(glGetUniformLocation(s->program, "panel"), pane.x, pane.y, pane.w, pane.h);
	glUniform4i(glGetUniformLocation(s->program, "win"), s->win.x, s->win.y, s->win.w, s->win.h);
	glUniform2i(glGetUniformLocation(s->program, "hot"), s->x, s->y);
	glUniform2ui(glGetUniformLocation(s->program, "scroll"), s->u, s->v);
	glDrawArrays(GL_TRIANGLES, 0, 3);
	glUseProgram(0);
	s->area += b.w * b.h;
	s->last[s->calls++ % 2] = b;
	return 0;
}

static int redirect(void *arg, struct n150_box b)
{
	struct n150_canvas *c = arg;
	CHECK(b.w == pane.w && b.h == 1);
	glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
	    GL_TEXTURE_2D, c->tex[1], 0);
	return 0;
}

static int fail(void *arg, struct n150_box b)
{
	return paint(arg, b) - 1;
}

static bool inside(struct n150_box b, int x, int y)
{
	return x >= b.x && y >= b.y && x < b.x + b.w && y < b.y + b.h;
}

/* Recompute each panel pixel independently from the current scroll offset,
 * window and pointer. Never use the copied texture, damage or shader output
 * as a reference. Check even the pixels outside the damage. */
static void verify(const struct content *s, GLuint fbo, bool top)
{
	glBindFramebuffer(GL_READ_FRAMEBUFFER, fbo);
	glReadBuffer(GL_COLOR_ATTACHMENT0);
	CHECK(glCheckFramebufferStatus(GL_READ_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
	glReadPixels(0, 0, N150_H, N150_W, GL_RGBA, GL_UNSIGNED_BYTE, panel);
	glBindFramebuffer(GL_READ_FRAMEBUFFER, 0);
	CHECK(glGetError() == GL_NO_ERROR);
	for (int row = 0; row < N150_W; ++row)
	for (int col = 0; col < N150_H; ++col) {
		int x = top ? row : N150_W - row - 1;
		int y = N150_H - col - 1;
		uint32_t u = x, v = y;
		if (inside(pane, x, y)) {
			u += s->u;
			v += s->v;
		}
		uint8_t rgb[3] = { u + 3*v, v ^ (u >> 3), 17*u + 31*v };
		if (inside(s->win, x, y)) {
			const uint8_t title[] = {198,107,93}, body[] = {32,59,103};
			memcpy(rgb, y - s->win.y < 19 ? title : body, 3);
		}
		if ((x == s->x && abs(y - s->y) <= 6) ||
		    (y == s->y && abs(x - s->x) <= 8))
			memset(rgb, 255, 3);
		if (inside(s->scene, x, y)) {
			int sx = (2*(x - s->scene.x) + 1) * SCENE_W / (2*s->scene.w);
			int sy = (2*(y - s->scene.y) + 1) * SCENE_H / (2*s->scene.h);
			memcpy(rgb, resolved[(SCENE_H - 1 - sy)*SCENE_W + sx], 3);
		}
		const uint8_t *p = panel[row*N150_H + col];
		if (memcmp(p, rgb, 3) || p[3] != 255) {
			fprintf(stderr, "mismatch frame=%u logical=%d,%d stored=%d,%d "
			    "rgba=%u,%u,%u,%u expected=%u,%u,%u,255\n",
			    frames, x, y, col, row, p[0], p[1], p[2], p[3],
			    rgb[0], rgb[1], rgb[2]);
			exit(2);
		}
	}
	checked += N150_W * N150_H;
}

static int drain(struct n150_canvas *c)
{
	int64_t end = now(CLOCK_MONOTONIC) + 5000000000LL;
	const struct timespec delay = { .tv_nsec = 100000 };
	int rc;
	while ((rc = n150_canvas_poll(c)) == N150_PENDING) {
		CHECK(now(CLOCK_MONOTONIC) < end);
		CHECK(!nanosleep(&delay, NULL));
	}
	return rc;
}

static void poison(GLuint fbo)
{
	GLenum none = GL_NONE;
	glBindFramebuffer(GL_FRAMEBUFFER, fbo);
	glDrawBuffers(1, &none);
	glReadBuffer(none);
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	glEnable(GL_SCISSOR_TEST);
	glScissor(0, 0, 1, 1);
	glEnable(GL_BLEND);
	glBlendFunc(GL_ZERO, GL_ZERO);
	glEnable(GL_RASTERIZER_DISCARD);
	glColorMask(GL_FALSE, GL_FALSE, GL_FALSE, GL_FALSE);
	CHECK(glGetError() == GL_NO_ERROR);
}

static void show(struct n150_canvas *c, struct content *s, unsigned slot, bool top,
    bool retain)
{
	struct n150_frame *f = c->frame[slot];
	poison(f->write_fb);
	int64_t start = now(CLOCK_MONOTONIC);
	CHECK(!n150_canvas_submit(c, slot, top));
	CHECK(c->phase == CANVAS_BUSY && f->phase == N150_RENDERING);
	CHECK(n150_canvas_submit(c, 1-slot, top) < 0 && n150_paint(c, full, paint, s) < 0);
	CHECK(n150_canvas_mode(c, 99, N150_H, N150_W) < 0 && n150_canvas_fini(c) < 0);
	CHECK(drain(c) == N150_COMPLETE);
	CHECK(frames < sizeof(delay) / sizeof(*delay));
	delay[frames] = (now(CLOCK_MONOTONIC) - start) / 1000;
	CHECK(f->phase == N150_READY && !c->dirty[slot].count && !c->fence);
	CHECK(n150_canvas_submit(c, slot, top) < 0 && n150_canvas_fini(c) < 0);
	verify(s, f->write_fb, top);
	if (!retain) {
		CHECK(!n150_discard(f));
		CHECK(n150_canvas_submit(c, slot, top) == 1);
	}
	++frames;
}

static struct n150_box hotspot(int x, int y)
{
	int left = x < 8 ? 0 : x - 8, right = x + 9 > N150_W ? N150_W : x + 9;
	int up = y < 6 ? 0 : y - 6, down = y + 7 > N150_H ? N150_H : y + 7;
	return (struct n150_box){left, up, right - left, down - up};
}

static void motion(struct n150_canvas *c, struct content *s, enum n150_motion kind,
    int x, int y, int lx, int ly)
{
	struct n150_box old = hotspot(s->x, s->y);
	CHECK(!n150_pointer(c, c->generation, kind, x, y, &s->x, &s->y));
	CHECK(s->x == lx && s->y == ly);
	CHECK(!n150_paint(c, old, paint, s));
	CHECK(!n150_paint(c, hotspot(lx, ly), paint, s));
}

static void scroll(struct n150_canvas *c, struct content *s, int dx, int dy)
{
	s->u -= (uint32_t)dx;
	s->v -= (uint32_t)dy;
	s->area = s->calls = 0;
	poison(c->fb[0]);
	poison(c->fb[1]);
	CHECK(!n150_scroll(c, pane, dx, dy, paint, s));
	int64_t w = pane.w - llabs((int64_t)dx), h = pane.h - llabs((int64_t)dy);
	unsigned kept = w > 0 && h > 0 ? (unsigned)(w*h) : 0;
	CHECK(s->area == pane.w * pane.h - kept);
	CHECK(s->calls == (kept ? (unsigned)((dx != 0) + (dy != 0)) : 1));
	if (s->calls == 2) {
		struct n150_box a = s->last[0], b = s->last[1];
		CHECK(a.y + a.h <= b.y || b.y + b.h <= a.y);
	}
	repainted += s->area;
	moved += kept;
}

static void exercise(struct n150_canvas *c, struct content *s)
{
	struct n150_frame *a = c->frame[0], *b = c->frame[1];
	CHECK(n150_canvas_mode(c, 0, N150_H, N150_W) < 0);
	CHECK(n150_canvas_mode(c, 1, N150_W, N150_H) == 1);
	CHECK(n150_pointer(c, 1, N150_PANEL_PIXEL, 1, 1, &s->x, &s->y) < 0);
	CHECK(n150_paint(c, full, paint, s) < 0);
	CHECK(!n150_canvas_mode(c, 2, N150_H, N150_W));
	CHECK(n150_canvas_mode(c, 2, N150_H, N150_W) < 0);
	CHECK(n150_paint(c, pane, paint, s) < 0 && n150_canvas_submit(c, 0, true) < 0);
	const struct n150_box bad[] = {
		{0,0,0,1}, {0,0,1,-1}, {-1,1,1,1}, {1,-1,1,1},
		{N150_W,0,1,1}, {0,N150_H,1,1}, {INT_MAX,1,INT_MAX,1}, {1,1,1,INT_MAX}
	};
	for (unsigned i = 0; i < sizeof(bad)/sizeof(*bad); ++i) {
		CHECK(n150_paint(c, bad[i], paint, s) < 0);
		CHECK(n150_draw_damage(a, &c->pass, c->tex[0], true, true, bad+i, 1) < 0);
		CHECK(a->phase == N150_FREE && !a->fence);
	}
	CHECK(!n150_valid_damage(&full, N150_DIRTY_MAX + 1));
	CHECK(!n150_valid_damage(&full, 0) && !n150_valid_damage(NULL, 1));
	CHECK(!n150_paint(c, full, paint, s));
	/* Both the desktop and scratch are full-sized RGBA8 textures. A
	 * previous pass can redirect either FBO without causing a GL error. */
	for (unsigned i = 0; i < 2; i++) {
		glBindFramebuffer(GL_DRAW_FRAMEBUFFER, c->fb[i]);
		glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
		    GL_TEXTURE_2D, c->tex[1-i], 0);
		CHECK(glCheckFramebufferStatus(GL_DRAW_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
		glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
		if (!i) {
			CHECK(n150_canvas_fill(c, pane, 0xffffff) < 0);
			CHECK(n150_canvas_submit(c, 0, true) < 0 && !a->fence);
		}
		CHECK(n150_canvas_copy(c, pane, 0, 0) < 0);
		CHECK(n150_scroll(c, pane, 1, 0, paint, s) < 0);
		CHECK(c->valid && c->phase == CANVAS_IDLE && glGetError() == GL_NO_ERROR);
		glBindFramebuffer(GL_DRAW_FRAMEBUFFER, c->fb[i]);
		glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
		    GL_TEXTURE_2D, c->tex[i], 0);
		glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
	}
	/* The first strip changes the attachment inside the callback. */
	CHECK(n150_scroll(c, pane, 1, 1, redirect, c) < 0);
	CHECK(!c->valid && c->phase == CANVAS_IDLE && glGetError() == GL_NO_ERROR);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, c->fb[0]);
	glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0,
	    GL_TEXTURE_2D, c->tex[0], 0);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
	CHECK(n150_canvas_submit(c, 0, true) < 0 && !a->fence);
	CHECK(!n150_paint(c, full, paint, s));
	puts("Rejected desktop/scratch redirection and mid-scroll replacement");
	/* GL still reports a complete framebuffer after swapping the two
	 * renderbuffers. The old check only compared the EGLImage field. */
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, a->write_fb);
	glFramebufferRenderbuffer(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, b->rb);
	CHECK(glCheckFramebufferStatus(GL_DRAW_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
	CHECK(n150_canvas_submit(c, 0, true) < 0 && !a->fence && a->phase == N150_FREE);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, a->write_fb);
	glFramebufferRenderbuffer(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, a->rb);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
	struct n150_frame saved = *a;
	a->write_fb = b->write_fb;
	a->rb = b->rb;
	CHECK(n150_canvas_submit(c, 0, true) < 0 && !a->fence && a->phase == N150_FREE);
	*a = saved;
	CHECK(!n150_canvas_submit(c, 0, true) && n150_discard(a) == 1);
	CHECK(drain(c) == N150_DROPPED && !c->fence && a->phase == N150_FREE);
	show(c, s, 0, true, true);
	show(c, s, 1, false, false);
	CHECK(n150_canvas_mode(c, 3, N150_H, N150_W) < 0);
	scroll(c, s, 0, 0);
	CHECK(n150_canvas_submit(c, 1, false) == 1);

	/* Old output retained for two changes. A repair using only the newest
	 * damage misses the first window move on its next reuse. */
	for (int i = 0; i < 2; ++i) {
		struct n150_box old = s->win;
		s->win = (struct n150_box){80 + 360*i, 21, 267, 124};
		CHECK(!n150_paint(c, old, paint, s) && !n150_paint(c, s->win, paint, s));
		CHECK(n150_canvas_submit(c, 0, true) < 0);
		show(c, s, 1, false, false);
	}
	CHECK(c->dirty[0].count == 3 && !n150_discard(a));
	show(c, s, 0, true, false);
	const int shifts[][2] = {
		{0,1}, {0,-1}, {3,0}, {-7,0}, {11,17}, {-19,13}, {5,-21}, {-23,-29},
		{1286,722}, {-1286,-722}, {1287,0}, {0,-723}, {INT_MIN,INT_MAX},
		{13,11}, {13,-4}, {-2,-2}
	};
	for (unsigned i = 0; i < sizeof(shifts)/sizeof(*shifts); ++i) {
		scroll(c, s, shifts[i][0], shifts[i][1]);
		show(c, s, i%2, i%2 == 0, false);
	}
	CHECK(n150_scroll(c, pane, 5, 5, fail, s) < 0);
	CHECK(!c->valid && n150_canvas_submit(c, 0, true) < 0);
	CHECK(n150_paint(c, pane, paint, s) < 0 && !n150_paint(c, full, paint, s));
	show(c, s, 0, false, false);
	show(c, s, 1, true, false);
	for (int k = 0; k <= N150_DIRTY_MAX; ++k)
		CHECK(!n150_paint(c, (struct n150_box){2*k,1,1,1}, paint, s));
	CHECK(c->dirty[0].count == 1 && c->dirty[0].box[0].w == N150_W &&
	    c->dirty[0].box[0].h == N150_H);
	show(c, s, 0, false, false);
	CHECK(!n150_canvas_mode(c, 3, N150_H, N150_W));
	CHECK(n150_pointer(c, 2, N150_PANEL_PIXEL, 0, 0, &s->x, &s->y) < 0);
	CHECK(n150_pointer(c, 3, N150_PANEL_PIXEL, 1200, 0, &s->x, &s->y) < 0);
	CHECK(n150_pointer(c, 3, N150_LOGICAL_PIXEL, -1, 0, &s->x, &s->y) < 0);
	CHECK(n150_pointer(c, 3, N150_LOGICAL_PIXEL, 45, 98, &s->x, &s->x) < 0);
	CHECK(s->x == 0 && s->y == 0);
	CHECK(!n150_paint(c, full, paint, s));
	const int corners[][4] = {
		{0,0,0,1199}, {0,1919,1919,1199}, {1199,1919,1919,0},
		{1199,0,0,0}, {551,962,962,648}
	};
	for (unsigned i = 0; i < sizeof(corners)/sizeof(*corners); ++i) {
		const int *q = corners[i];
		motion(c, s, N150_PANEL_PIXEL, q[0], q[1], q[2], q[3]);
		show(c, s, i%2, i%2 == 0, false);
	}
	motion(c, s, N150_LOGICAL_PIXEL, 700, 500, 700, 500);
	show(c, s, 1, false, false);
	motion(c, s, N150_LOGICAL_DELTA, 83, -51, 783, 449);
	show(c, s, 0, true, false);
	motion(c, s, N150_LOGICAL_DELTA, INT_MAX, INT_MIN, 1919, 0);
	show(c, s, 1, false, false);
	CHECK(a->phase == N150_FREE && b->phase == N150_FREE);
}

static void current(EGLDisplay d, EGLContext ctx)
{
	CHECK(eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx));
}

static void windows(struct n150_canvas *c, struct content *s, EGLContext producer)
{
	struct n150_scene scene = {0};
	EGLDisplay d = c->display;
	current(d, producer);
	CHECK(!n150_scene_init(&scene));
	struct n150_box old;
	CHECK(n150_window_damage((struct n150_box){0,0,1,1}, NULL) < 0);
	CHECK(n150_window_damage((struct n150_box){INT_MIN,0,1,1}, &old) < 0);
	CHECK(n150_window_damage((struct n150_box){0,0,INT_MAX,INT_MAX}, &old) < 0);
	CHECK(n150_window_damage((struct n150_box){INT_MAX,0,2,2}, &old) < 0);
	CHECK(n150_window_damage((struct n150_box){-50,10,50,24}, &old) < 0);
	CHECK(!n150_window_damage((struct n150_box){-49,1199,50,24}, &old));
	CHECK(old.x == 0 && old.y == 1199 && old.w == 1 && old.h == 1);
	for (unsigned j = 0; j < 13; ++j) {
		unsigned slot = j & 1;
		/* Flip one retained output's row order without full canvas damage. */
		bool top = (slot == 0) != (j == 5);
		struct n150_frame *f = c->frame[slot];
		current(d, producer);
		CHECK(!n150_scene_draw(&scene, 5*j));
		CHECK(n150_canvas_window(c, &scene, full, slot, top) < 0);
		current(d, c->context);
		CHECK(n150_canvas_window(c, &scene, (struct n150_box){0}, slot, top) < 0);
		CHECK(n150_canvas_window(c, &scene, full, 2, top) < 0);
		CHECK(scene.phase == SCENE_DRAWN && scene.ready);
		CHECK(n150_canvas_window(c, &scene, (struct n150_box){-5,0,5,4}, slot, top) < 0);
		CHECK(scene.phase == SCENE_DRAWN && scene.ready);
		if (s->scene.w) {
			CHECK(!n150_window_damage(s->scene, &old));
			CHECK(!n150_paint(c, old, paint, s));
		}
		scroll(c, s, j % 3 ? 5 : -1, -7);
		/* Odd integer reduction ratios keep sample centers unambiguous. */
		int factor = (j % 3) ? 5 : 15;
		s->scene = (struct n150_box){80 + 115*(int)j, 923,
		    SCENE_W / factor, SCENE_H / factor};
		if (j >= 9) {
			s->scene.x = j & 1 ? -37 : N150_W - 91;
			s->scene.y = j & 2 ? -25 : N150_H - 41;
		}
		CHECK(!n150_canvas_window(c, &scene, s->scene, slot, top));
		CHECK(scene.phase == SCENE_LOAN && c->scene == &scene &&
		    f->src_fb && f->fence && f->fence == scene.completion);
		CHECK(n150_canvas_window(c, &scene, full, slot, top) < 0);
		current(d, producer);
		CHECK(n150_scene_draw(&scene, 0) < 0 && n150_scene_fini(&scene) < 0);
		CHECK(n150_canvas_poll(c) < 0 && c->phase == CANVAS_BUSY);
		current(d, c->context);
		if (!j)
			CHECK(n150_discard(f) == 1);
		CHECK(drain(c) == (j ? N150_COMPLETE : N150_DROPPED));
		CHECK(!c->scene && !c->fence && !f->src_fb && !f->fence && !scene.loan &&
		    !scene.ready && !scene.completion && scene.phase == SCENE_IDLE);
		if (!j) {
			CHECK(f->phase == N150_FREE);
			continue;
		}
		CHECK(f->phase == N150_READY);
		current(d, producer);
		glBindFramebuffer(GL_READ_FRAMEBUFFER, scene.resolve);
		glReadBuffer(GL_COLOR_ATTACHMENT0);
		glReadPixels(0,0,SCENE_W,SCENE_H,GL_RGBA,GL_UNSIGNED_BYTE,resolved);
		glBindFramebuffer(GL_READ_FRAMEBUFFER, 0);
		CHECK(glGetError() == GL_NO_ERROR);
		current(d, c->context);
		verify(s, f->write_fb, top);
		CHECK(!n150_discard(f));
		++frames;
	}
	current(d, producer);
	CHECK(!n150_scene_fini(&scene));
	current(d, c->context);
}

/* Reuse the readback array as a logical CPU reference after 3D ends.
 * Apply memmove in row order independently of the GLES scratch blit. */
static void fill_reference(struct n150_canvas *c, struct n150_box r, unsigned color)
{
	poison(c->fb[0]);
	CHECK(!n150_canvas_fill(c, r, color));
	const uint8_t rgba[] = {color >> 16, color >> 8, color, 255};
	for (int y = r.y; y < r.y + r.h; ++y)
	for (int x = r.x; x < r.x + r.w; ++x)
		memcpy(resolved[y*N150_W+x], rgba, 4);
}

static void copy_reference(struct n150_canvas *c, struct n150_box src, int x, int y)
{
	poison(c->fb[0]);
	poison(c->fb[1]);
	CHECK(!n150_canvas_copy(c, src, x, y));
	for (int i = 0; i < src.h; ++i) {
		int row = y > src.y ? src.h - 1 - i : i;
		memmove(resolved[(y+row)*N150_W+x], resolved[(src.y+row)*N150_W+src.x],
		    4*(size_t)src.w);
	}
}

static void blit_output(struct n150_canvas *c, unsigned slot, bool top)
{
	struct n150_frame *f = c->frame[slot];
	CHECK(!n150_canvas_submit(c, slot, top));
	CHECK(n150_canvas_fill(c, full, 0) < 0 && n150_canvas_copy(c, pane, 0, 0) < 0);
	CHECK(drain(c) == N150_COMPLETE);
	glBindFramebuffer(GL_READ_FRAMEBUFFER, f->write_fb);
	glReadBuffer(GL_COLOR_ATTACHMENT0);
	glReadPixels(0, 0, N150_H, N150_W, GL_RGBA, GL_UNSIGNED_BYTE, panel);
	glBindFramebuffer(GL_READ_FRAMEBUFFER, 0);
	CHECK(glGetError() == GL_NO_ERROR);
	for (int y = 0; y < N150_H; ++y)
	for (int x = 0; x < N150_W; ++x) {
		unsigned pos = (top ? x : N150_W-1-x)*N150_H + N150_H-1-y;
		if (memcmp(panel[pos], resolved[y*N150_W+x], 4)) {
			fprintf(stderr, "mismatch frame=%u copy/fill logical=%d,%d\n", frames, x, y);
			exit(2);
		}
	}
	CHECK(!n150_discard(f));
	++frames;
	checked += N150_W*N150_H;
}

static void rectangles(struct n150_canvas *c)
{
	CHECK(!n150_canvas_mode(c, 4, N150_H, N150_W));
	CHECK(n150_canvas_copy(c, pane, 0, 0) < 0 && n150_canvas_fill(c, pane, 1) < 0);
	CHECK(n150_canvas_fill(c, full, 0xff000000u) < 0);
	fill_reference(c, full, 0x0d2751);
	fill_reference(c, pane, 0x818283);
	fill_reference(c, (struct n150_box){252,180,3,150}, 0xfd0604);
	fill_reference(c, (struct n150_box){300,250,420,277}, 0x18b901);
	fill_reference(c, (struct n150_box){1919,1199,1,1}, 0xef05dc);
	blit_output(c, 0, true);
	blit_output(c, 1, false);
	CHECK(n150_canvas_copy(c, pane, INT_MAX, 0) < 0);
	CHECK(n150_canvas_copy(c, pane, 0, INT_MIN) < 0);
	CHECK(n150_canvas_copy(c, pane, pane.x, pane.y) == 0 && !c->dirty[0].count);
	copy_reference(c, pane, 268, 193);
	copy_reference(c, (struct n150_box){1919,1199,1,1}, 0, 0);
	blit_output(c, 0, true);
	copy_reference(c, (struct n150_box){267,192,721,405}, 111, 28);
	copy_reference(c, (struct n150_box){0,0,320,192}, 1600, 1008);
	blit_output(c, 1, false);
	blit_output(c, 0, true);
	printf("GLES fill and overlapping copy verified, 5 outputs, %u total frames, "
	    "%llu total pixels\n", frames, (unsigned long long)checked);
}

static void require(const char *variable, const char *value)
{
	const char *actual = getenv(variable);
	CHECK(actual && !strcmp(actual, value));
}

int main(void)
{
	require("LIBGL_ALWAYS_SOFTWARE", "1");
	require("GALLIUM_DRIVER", "llvmpipe");
	require("EGL_PLATFORM", "surfaceless");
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
	EGLContext ctx = eglCreateContext(d, cfg, EGL_NO_CONTEXT, version);
	CHECK(ctx && eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx));
	const char *renderer = (const char *)glGetString(GL_RENDERER);
	CHECK(renderer && strstr(renderer, "llvmpipe"));
	printf("CPU-only EGL %d.%d, %s, %s\n", major, minor, renderer, glGetString(GL_VERSION));

	struct n150_frame f[2] = {0};
	struct n150_canvas c = {0};
	GLuint tex[2];
	EGLImageKHR dest[2];
	PFNEGLCREATEIMAGEKHRPROC create =
	    (PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
	PFNEGLDESTROYIMAGEKHRPROC destroy =
	    (PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
	const EGLint keep[] = { EGL_IMAGE_PRESERVED_KHR, EGL_TRUE, EGL_NONE };
	CHECK(create && destroy);
	glGenTextures(2, tex);
	for (unsigned i = 0; i < 2; ++i) {
		glBindTexture(GL_TEXTURE_2D, tex[i]);
		glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, N150_H, N150_W);
		dest[i] = create(d, ctx, EGL_GL_TEXTURE_2D_KHR, (EGLClientBuffer)(uintptr_t)tex[i], keep);
		CHECK(dest[i] && !n150_gl_init(f+i, dest[i]));
	}
	CHECK(n150_canvas_init(&c, f, f) < 0);
	CHECK(!n150_canvas_init(&c, f, f+1));
	CHECK(n150_canvas_init(&c, f, f+1) < 0);
	struct content s = {.program = build(), .win = {1517,981,267,124}};
	int64_t start = now(CLOCK_MONOTONIC), cpu = now(CLOCK_PROCESS_CPUTIME_ID);
	exercise(&c, &s);
	cpu = now(CLOCK_PROCESS_CPUTIME_ID) - cpu;
	int64_t wall = now(CLOCK_MONOTONIC) - start;
	qsort(delay, frames, sizeof(*delay), order);
	printf("frames=%u pixels=%llu scroll_kept=%llu scroll_painted=%llu\n",
	    frames, (unsigned long long)checked, (unsigned long long)moved,
	    (unsigned long long)repainted);
	printf("rotate_to_fence_us p50=%lld p95=%lld p99=%lld "
	    "test_cpu_us=%lld test_wall_us=%lld\n",
	    (long long)delay[(frames*50+99)/100-1], (long long)delay[(frames*95+99)/100-1],
	    (long long)delay[(frames*99+99)/100-1], (long long)(cpu/1000),
	    (long long)(wall/1000));
	EGLContext producer = eglCreateContext(d, cfg, ctx, version);
	CHECK(producer);
	windows(&c, &s, producer);
	CHECK(eglDestroyContext(d, producer));
	printf("mixed 2D+3D=12 clipped=4 cancelled=1 total_frames=%u total_pixels=%llu\n",
	    frames, (unsigned long long)checked);
	rectangles(&c);
	CHECK(!n150_canvas_fini(&c));
	glDeleteProgram(s.program);
	for (int i = 0; i < 2; ++i) {
		CHECK(!n150_gl_fini(f+i));
		CHECK(destroy(d, dest[i]));
	}
	glDeleteTextures(2, tex);
	CHECK(glGetError() == GL_NO_ERROR);
	CHECK(eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT));
	CHECK(eglDestroyContext(d, ctx) && eglTerminate(d));
	puts("Two retained outputs, window moves, clipped cursor and scroll PASS (CPU only)");
	return 0;
}
