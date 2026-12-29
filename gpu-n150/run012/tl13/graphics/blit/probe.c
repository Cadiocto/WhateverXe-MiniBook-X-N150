// SPDX-License-Identifier: MIT
/* Standalone test body. The caller owns an offscreen EGL context. */
#include "probe.h"
#ifdef NDEBUG
#error Qualification requires assertions
#endif
#include "reference.h"
#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define COUNT(a) (sizeof(a)/sizeof((a)[0]))
#define ALL {0, 0, N150_W, N150_H}
static const struct n150_box full = ALL;
static const struct n150_blit dot = {N150_FILL, {9, 8, 1, 1}, ALL, 0, 0, 0xa051fb};
static struct rgba actual[N150_H*N150_W];
_Static_assert(sizeof(*actual) == 4, "RGBA8");
static unsigned frames, reads, commands, batches, refusals, controls;

static GLuint shader(GLenum kind, const char *text)
{
	GLuint name = glCreateShader(kind);
	GLint ok;
	glShaderSource(name, 1, &text, NULL);
	glCompileShader(name);
	glGetShaderiv(name, GL_COMPILE_STATUS, &ok);
	assert(ok);
	return name;
}

static int pattern(void *arg, struct n150_box box)
{
	(void)arg;
	assert(box.x == 0 && box.y == 0 && box.w == N150_W && box.h == N150_H);
	GLuint v = shader(GL_VERTEX_SHADER,
	    "#version 310 es\n"
	    "void main(){ vec2 p=vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);"
	    "gl_Position=vec4(2.0*p-1.0,0.0,1.0); }");
	GLuint f = shader(GL_FRAGMENT_SHADER,
	    "#version 310 es\nprecision highp float; precision highp int;"
	    "out vec4 color; void main(){uvec2 p=uvec2(gl_FragCoord.xy);"
	    "uvec3 c=uvec3(p.x+p.y*13u,p.y*7u-p.x,(p.x/256u)*16u+p.y/256u);"
	    "color=vec4(vec3(c&255u),255.0)/255.0;}");
	GLuint p = glCreateProgram();
	glAttachShader(p, v);
	glAttachShader(p, f);
	glLinkProgram(p);
	GLint ok;
	glGetProgramiv(p, GL_LINK_STATUS, &ok);
	assert(ok);
	glUseProgram(p);
	glDrawArrays(GL_TRIANGLES, 0, 3);
	glUseProgram(0);
	glDeleteShader(v);
	glDeleteShader(f);
	glDeleteProgram(p);
	return 0;
}

static void verify(GLuint fb, bool panel, bool top, bool control)
{
	glBindFramebuffer(GL_READ_FRAMEBUFFER, fb);
	assert(glCheckFramebufferStatus(GL_READ_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
	glReadBuffer(GL_COLOR_ATTACHMENT0);
	glReadPixels(0, 0, panel ? N150_H : N150_W, panel ? N150_W : N150_H,
	    GL_RGBA, GL_UNSIGNED_BYTE, actual);
	glBindFramebuffer(GL_READ_FRAMEBUFFER, 0);
	assert(glGetError() == GL_NO_ERROR);
	unsigned errors = reference_errors(actual, panel, top);
	if (errors) {
		fprintf(stderr, "mismatch frame=%u panel=%d top=%d pixels=%u\n",
		    frames, panel, top, errors);
		exit(2);
	}
	++reads;
	if (control) {
		actual[0].r ^= 1;
		actual[COUNT(actual)/2].g ^= 1;
		actual[COUNT(actual)-1].a ^= 1;
		assert(reference_errors(actual, panel, top) == 3);
		controls += 3;
	}
}

static void show(struct n150_canvas *c, unsigned slot, bool top, bool cancel)
{
	assert(!n150_canvas_submit(c, slot, top));
	struct n150_frame *frame = c->frame[slot];
	assert(n150_blit_batch(c, c->generation, &dot, 1) == N150_BLIT_INVALID);
	if (cancel)
		assert(n150_discard(frame) == 1);
	int rc = N150_PENDING;
	for (int i = 0; i < 5000 && rc == N150_PENDING; ++i) {
		rc = n150_canvas_poll(c);
		if (rc == N150_PENDING) {
			const struct timespec delay = {0, 1000000};
			nanosleep(&delay, NULL);
		}
	}
	assert(!c->fence && !frame->fence && c->phase == CANVAS_IDLE);
	if (cancel) {
		assert(rc == N150_DROPPED && frame->phase == N150_FREE && c->dirty[slot].count);
		return;
	}
	assert(rc == N150_COMPLETE && frame->phase == N150_READY && !c->dirty[slot].count);
	verify(c->fb[0], false, false, frames == 0);
	verify(frame->write_fb, true, top, frames < 2);
	assert(!n150_discard(frame));
	assert(n150_canvas_submit(c, slot, top) == 1);
	++frames;
}

static void batch(struct n150_canvas *c, const struct n150_blit *ops, unsigned n, int expect)
{
	assert(n150_blit_batch(c, c->generation, ops, n) == expect);
	if (expect < 0) {
		++refusals;
		return;
	}
	for (unsigned i = 0; i < n; ++i)
		reference_apply(ops+i);
	commands += n;
	++batches;
}

static void rejection(struct n150_canvas *c)
{
	assert(!c->dirty[0].count && !c->dirty[1].count);
	batch(c, NULL, 1, N150_BLIT_INVALID);
	batch(c, &dot, 0, N150_BLIT_INVALID);
	batch(c, &dot, N150_BLIT_MAX+1, N150_BLIT_INVALID);
	assert(n150_blit_batch(c, c->generation+1, &dot, 1) == N150_BLIT_INVALID);
	for (int k = 0; k < 8; ++k) {
		struct n150_blit ops[] = {dot, dot};
		switch (k) {
		case 0: ops[1].dst.w = 0; break;
		case 1: ops[1].dst.h = INT_MIN; break;
		case 2: ops[1].clip.w = -1; break;
		case 3: ops[1].clip.h = INT_MIN; break;
		case 4: ops[1].rgb = 0x1000000; break;
		case 5: ops[1].x = INT_MIN; break;
		case 6: ops[1].kind = N150_COPY; break;
		case 7: ops[1].kind = (enum n150_blit_kind)99; break;
		}
		batch(c, ops, COUNT(ops), N150_BLIT_INVALID);
	}
	const struct n150_blit hidden[] = {
		{N150_FILL, {INT_MIN,0,INT_MAX,5}, ALL, 0, 0, 7},
		{N150_FILL, {INT_MAX,0,INT_MAX,5}, ALL, 0, 0, 7},
		{N150_FILL, ALL, {0,0,0,1200}, 0, 0, 7},
		{N150_COPY, ALL, ALL, INT_MIN,INT_MAX,0},
		{N150_COPY, ALL, ALL, 0,0,0},
		{N150_SCROLL, ALL, ALL, 0,0,5}
	};
	batch(c, hidden, COUNT(hidden), N150_BLIT_EMPTY);
	assert(!c->dirty[0].count && !c->dirty[1].count);
	verify(c->fb[0], false, false, false);
}

static unsigned rand_word(void)
{
	static uint32_t state = 0x46d41200;
	state = state * 1664525u + 1013904223u;
	return state;
}

void n150_blit_qualify(struct n150_canvas *c)
{
	assert(!n150_canvas_mode(c, 1, N150_H, N150_W));
	assert(n150_blit_batch(c, 1, &dot, 1) == N150_BLIT_INVALID);
	assert(!n150_paint(c, full, pattern, NULL));
	reference_seed();
	show(c, 0, true, false);
	show(c, 1, false, false);
	rejection(c);
	/* Negative control in GL itself. A wrong fill must change exactly
	 * one logical pixel before the independent reference is updated. */
	assert(!n150_blit_batch(c, 1, &dot, 1));
	glBindFramebuffer(GL_READ_FRAMEBUFFER, c->fb[0]);
	glReadBuffer(GL_COLOR_ATTACHMENT0);
	glReadPixels(0, 0, N150_W, N150_H, GL_RGBA, GL_UNSIGNED_BYTE, actual);
	glBindFramebuffer(GL_READ_FRAMEBUFFER, 0);
	assert(glGetError() == GL_NO_ERROR && reference_errors(actual, false, false) == 1);
	++controls;
	reference_apply(&dot);
	show(c, 0, true, false);
	const struct n150_blit cases[] = {
		{N150_FILL, {-17,-4,40,9}, {2,1,80,6}, 0,0,0xef25b1},
		{N150_COPY, {25,27,833,419}, ALL, 10,17,0},
		{N150_COPY, {7,43,833,419}, ALL, 25,27,0},
		{N150_COPY, {85,39,748,419}, ALL, 7,43,0},
		{N150_COPY, {73,27,740,419}, ALL, 85,39,0},
		{N150_COPY, {-5,90,600,250}, {15,105,200,100}, 700,9,0},
		{N150_COPY, {1600,970,500,500}, ALL, -24,-32,0},
		{N150_COPY, {967,393,500,500}, ALL, 1919,1199,0},
		{N150_FILL, {1919,1199,INT_MAX,INT_MAX}, ALL, 0,0,0x33ff09},
		{N150_SCROLL, {-30,140,600,500}, {2,3,200,300}, 11,17,0x45276a},
		{N150_SCROLL, {134,90,557,390}, ALL, -3,7,0x254600},
		{N150_SCROLL, {34,55,687,439}, ALL, -2,-1,0x00ff01},
		{N150_SCROLL, {108,65,1239,477}, ALL, 14,-21,0x04a559},
		{N150_SCROLL, {116,0,513,31}, ALL, INT_MIN,INT_MAX,0x1568a2},
		{N150_COPY, {INT_MIN+10,40,INT_MAX,20}, ALL, INT_MIN+11,16,0},
		{N150_COPY, {105,181,810,217}, {121,191,651,193}, 411,100,0}
	};
	assert(n150_canvas_fill(c, cases[0].dst, cases[0].rgb) < 0);
	assert(n150_canvas_copy(c, (struct n150_box){-24,-32,500,500},1600,970)<0);
	puts("Strict canvas rejected 2 out-of-bounds inputs. Testing clipped equivalents.");
	for (unsigned i = 0; i < COUNT(cases); ++i) {
		batch(c, cases+i, 1, N150_BLIT_OK);
		if (i == 6)
			show(c, i%2, !(i%2), true);
		show(c, i%2, !(i%2), false);
	}
	for (unsigned round = 0; round < 12; ++round) {
		struct n150_blit ops[8] = {dot};
		for (unsigned i = 1; i < COUNT(ops); ++i) {
			struct n150_blit *op = ops+i;
			op->kind = (enum n150_blit_kind)(rand_word()%3);
			op->dst.x = (int)(rand_word()%2000)-100;
			op->dst.y = (int)(rand_word()%1300)-100;
			op->dst.w = 1+(int)(rand_word()%800);
			op->dst.h = 1+(int)(rand_word()%510);
			op->clip = (struct n150_box){35, 18, 1859, 1143};
			if (op->kind != N150_FILL) {
				op->x = (int)(rand_word()%177)-88;
				op->y = (int)(rand_word()%111)-55;
				if (op->kind == N150_COPY) {
					op->x += op->dst.x;
					op->y += op->dst.y;
				}
			}
			if (op->kind != N150_COPY)
				op->rgb = rand_word() & 0xffffffu;
		}
		batch(c, ops, COUNT(ops), N150_BLIT_OK);
		show(c, round%2, round%4 < 2, false);
	}
	struct n150_blit line[N150_BLIT_MAX];
	for (unsigned i=0; i<COUNT(line); ++i) {
		line[i] = dot;
		line[i].dst.x = 2*i;
		line[i].rgb = i*0x010303u;
	}
	batch(c, line, COUNT(line), N150_BLIT_OK);
	for (unsigned slot=0; slot<2; ++slot) {
		assert(c->dirty[slot].count == 1 && c->dirty[slot].box[0].w == N150_W &&
		    c->dirty[slot].box[0].h == N150_H);
		show(c, slot, !slot, false);
	}

	/* A late scratch attachment failure leaves the first GL clear real.
	 * Refuse submission until a successful full repaint. */
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, c->fb[1]);
	glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, c->tex[0], 0);
	batch(c, cases, 2, N150_BLIT_FAILED);
	assert(!c->valid && c->phase==CANVAS_IDLE && n150_canvas_submit(c,0,true)<0);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, c->fb[1]);
	glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, c->tex[1], 0);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
	assert(n150_canvas_fill(c, dot.dst, 0) < 0 && !n150_paint(c, full, pattern, NULL));
	reference_seed();
	show(c, 0, true, false);
	show(c, 1, false, false);
	printf("GLES 2D PASS batches=%u requests=%u batch_refusals=%u cancels=1 outputs=%u "
	    "full_image_checks=%u pixels=%llu changed_pixels_detected=%u\n",
	    batches, commands, refusals, frames, reads, (unsigned long long)reads*COUNT(actual), controls);
}
