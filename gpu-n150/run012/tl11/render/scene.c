// SPDX-License-Identifier: MIT
#include "scene.h"
#include "n150-fbo.h"
#include <math.h>
#include <stdio.h>
#include <stddef.h>

static const char mesh_vs[] =
    "#version 310 es\n"
    "layout(location=0) in vec3 point;\n"
    "layout(location=1) in vec3 normal;\n"
    "uniform mat3 turn;\n"
    "uniform vec4 placement;\n"
    "out vec3 P, N;\n"
    "void main() {\n"
    "  P = placement.xyz + placement.w * (turn * point);\n"
    "  N = turn * normal;\n"
    "  gl_Position = vec4(P.xy * (1400.0 / vec2(960,600)),\n"
    "                     (-17.0 * P.z - 32.0) / 15.0, -P.z);\n"
    "}\n";

static const char mesh_fs[] =
    "#version 310 es\n"
    "precision highp float;\n"
    "in vec3 P, N;\n"
    "uniform vec3 albedo;\n"
    "out vec4 color;\n"
    "void main() {\n"
    "  vec3 n = normalize(N), l = normalize(vec3(-0.2,0.7,1.0));\n"
    "  vec3 h = normalize(l - normalize(P));\n"
    "  float diffuse = 0.25 + 0.65 * max(dot(n,l),0.0);\n"
    "  float specular = 0.15 * pow(max(dot(n,h),0.0),24.0);\n"
    "  color = vec4(albedo * diffuse + specular,1.0);\n"
    "}\n";

/* Pixel-space triangle for coverage and rectangle for the blended 2D layer. */
static const char flat_vs[] =
    "#version 310 es\n"
    "uniform vec4 rect;\n"
    "void main() {\n"
    "  vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1);\n"
    "  gl_Position = vec4((rect.xy + p * rect.zw) / vec2(960,600) - 1.0,0,1);\n"
    "}\n";

static const char flat_fs[] =
    "#version 310 es\n"
    "precision highp float;\n"
    "uniform vec4 ink;\n"
    "out vec4 color;\n"
    "void main() { color = ink; }\n";

static GLuint shader(GLenum type, const char *src)
{
	GLuint obj = glCreateShader(type);
	GLint ok = 0;
	if (!obj)
		return 0;
	glShaderSource(obj, 1, &src, NULL);
	glCompileShader(obj);
	glGetShaderiv(obj, GL_COMPILE_STATUS, &ok);
	if (!ok) {
		char log[1024] = {0};
		glGetShaderInfoLog(obj, sizeof(log), NULL, log);
		fprintf(stderr, "scene shader %s\n", log);
		glDeleteShader(obj);
		return 0;
	}
	return obj;
}

static GLuint program(const char *vs, const char *fs)
{
	GLuint p = glCreateProgram();
	GLuint a = shader(GL_VERTEX_SHADER, vs), b = shader(GL_FRAGMENT_SHADER, fs);
	GLint ok = 0;
	if (p && a && b) {
		glAttachShader(p, a);
		glAttachShader(p, b);
		glLinkProgram(p);
		glGetProgramiv(p, GL_LINK_STATUS, &ok);
	}
	glDeleteShader(a);
	glDeleteShader(b);
	if (p && !ok) {
		char log[1024] = {0};
		glGetProgramInfoLog(p, sizeof(log), NULL, log);
		fprintf(stderr, "scene link %s\n", log);
		glDeleteProgram(p);
		return 0;
	}
	return p;
}

/* Per-face vertices retain sharp normals on the indexed mesh. */
struct vertex { GLfloat point[3], normal[3]; };
static void geometry(struct n150_scene *s)
{
	struct vertex vertices[24] = {0};
	GLushort indices[36];
	for (unsigned f = 0; f < 6; f++) {
		unsigned axis = f / 2;
		float sign = f % 2 ? -1.f : 1.f;
		for (unsigned i = 0; i < 4; i++) {
			struct vertex *v = vertices + f * 4 + i;
			v->point[axis] = v->normal[axis] = sign;
			v->point[(axis+1)%3] = i & 1 ? sign : -sign;
			v->point[(axis+2)%3] = i & 2 ? 1.f : -1.f;
		}
		const unsigned tri[] = {0, 1, 2, 2, 1, 3};
		for (unsigned i = 0; i < 6; i++)
			indices[f*6+i] = (GLushort)(f*4 + tri[i]);
	}
	glGenVertexArrays(1, &s->vao);
	glBindVertexArray(s->vao);
	glGenBuffers(1, &s->vbo);
	glBindBuffer(GL_ARRAY_BUFFER, s->vbo);
	glBufferData(GL_ARRAY_BUFFER, sizeof(vertices), vertices, GL_STATIC_DRAW);
	glGenBuffers(1, &s->ebo);
	glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, s->ebo);
	glBufferData(GL_ELEMENT_ARRAY_BUFFER, sizeof(indices), indices, GL_STATIC_DRAW);
	glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, sizeof(struct vertex), NULL);
	glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, sizeof(struct vertex),
	    (void *)offsetof(struct vertex,normal));
	glEnableVertexAttribArray(0);
	glEnableVertexAttribArray(1);
	glBindVertexArray(0);
}

static bool storage(GLuint *id, GLenum format, GLenum attachment)
{
	GLint count = 0;
	glGenRenderbuffers(1, id);
	glBindRenderbuffer(GL_RENDERBUFFER, *id);
	glRenderbufferStorageMultisample(GL_RENDERBUFFER, SCENE_SAMPLES,
	    format, SCENE_W, SCENE_H);
	glGetRenderbufferParameteriv(GL_RENDERBUFFER, GL_RENDERBUFFER_SAMPLES, &count);
	glFramebufferRenderbuffer(GL_FRAMEBUFFER, attachment, GL_RENDERBUFFER, *id);
	return *id && count == SCENE_SAMPLES && glGetError() == GL_NO_ERROR;
}

static bool producer(struct n150_scene *s)
{
	return s && s->producer && s->producer == eglGetCurrentContext() &&
	    s->display == eglGetCurrentDisplay();
}

static int release(struct n150_scene *s)
{
	PFNEGLDESTROYIMAGEKHRPROC destroy =
	    (PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
	s->phase = SCENE_HOLD;
	if (s->image && (!destroy || !destroy(s->display, s->image)))
		return -1;
	glDeleteFramebuffers(1, &s->multisample);
	glDeleteFramebuffers(1, &s->resolve);
	glDeleteRenderbuffers(1, &s->color);
	glDeleteRenderbuffers(1, &s->depth);
	glDeleteTextures(1, &s->texture);
	glDeleteVertexArrays(1, &s->vao);
	glDeleteBuffers(1, &s->vbo);
	glDeleteBuffers(1, &s->ebo);
	glDeleteProgram(s->mesh);
	glDeleteProgram(s->flat);
	if (glGetError() != GL_NO_ERROR)
		return -1;
	*s = (struct n150_scene){0};
	return 0;
}

int n150_scene_fini(struct n150_scene *s)
{
	if (!producer(s) || s->phase != SCENE_IDLE || s->ready || s->loan)
		return -1;
	return release(s);
}

int n150_scene_init(struct n150_scene *s)
{
	PFNEGLCREATEIMAGEKHRPROC create =
	    (PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
	const EGLint preserve[] = { EGL_IMAGE_PRESERVED_KHR, EGL_TRUE, EGL_NONE };
	if (!s || s->phase != SCENE_EMPTY || s->producer || !eglGetCurrentContext() ||
	    !create || !eglGetProcAddress("eglDestroyImageKHR") || glGetError() != GL_NO_ERROR)
		return -1;
	s->display = eglGetCurrentDisplay();
	s->producer = eglGetCurrentContext();
	s->mesh = program(mesh_vs, mesh_fs);
	s->flat = program(flat_vs, flat_fs);
	if (!s->mesh || !s->flat)
		goto fail;
	geometry(s);
	glGenFramebuffers(1, &s->multisample);
	glBindFramebuffer(GL_FRAMEBUFFER, s->multisample);
	if (!s->vao || !s->vbo || !s->ebo || !s->multisample ||
	    !storage(&s->color, GL_RGBA8, GL_COLOR_ATTACHMENT0) ||
	    !storage(&s->depth, GL_DEPTH_COMPONENT24, GL_DEPTH_ATTACHMENT) ||
	    glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
		goto fail;
	for (unsigned i = 0; i < SCENE_SAMPLES; i++)
		glGetMultisamplefv(GL_SAMPLE_POSITION, i, s->samples[i]);
	glGenTextures(1, &s->texture);
	glBindTexture(GL_TEXTURE_2D, s->texture);
	glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, SCENE_W, SCENE_H);
	glGenFramebuffers(1, &s->resolve);
	glBindFramebuffer(GL_FRAMEBUFFER, s->resolve);
	glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, s->texture, 0);
	if (!s->resolve || !s->texture ||
	    glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE ||
	    glGetError() != GL_NO_ERROR)
		goto fail;
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	glBindTexture(GL_TEXTURE_2D, 0);
	s->image = create(s->display, s->producer, EGL_GL_TEXTURE_2D_KHR,
	    (EGLClientBuffer)(uintptr_t)s->texture, preserve);
	if (!s->image || glGetError() != GL_NO_ERROR)
		goto fail;
	s->phase = SCENE_IDLE;
	return 0;
fail:
	(void)release(s);
	return -1;
}

static void cube(GLuint p, float pitch, float yaw,
    const GLfloat placement[4], const GLfloat color[3])
{
	const float cx = cosf(pitch), sx = sinf(pitch), cy = cosf(yaw), sy = sinf(yaw);
	const GLfloat rotation[] = { cy, 0, -sy, sx*sy, cx, sx*cy, cx*sy, -sx, cx*cy };
	glUniformMatrix3fv(glGetUniformLocation(p, "turn"), 1, GL_FALSE, rotation);
	glUniform4fv(glGetUniformLocation(p, "placement"), 1, placement);
	glUniform3fv(glGetUniformLocation(p, "albedo"), 1, color);
	glDrawElements(GL_TRIANGLES, 36, GL_UNSIGNED_SHORT, NULL);
}

int n150_scene_draw(struct n150_scene *s, unsigned frame)
{
	if (!producer(s) || s->phase != SCENE_IDLE || s->ready || s->loan ||
	    glGetError() != GL_NO_ERROR || !s->depth ||
	    !n150_fbo_matches(s->multisample, GL_RENDERBUFFER, s->color, s->depth) ||
	    !n150_fbo_matches(s->resolve, GL_TEXTURE, s->texture, 0))
		return -1;
	s->phase = SCENE_HOLD;
	const GLenum attachment = GL_COLOR_ATTACHMENT0;
	glBindFramebuffer(GL_FRAMEBUFFER, s->multisample);
	glDrawBuffers(1, &attachment);
	glReadBuffer(attachment);
	glViewport(0, 0, SCENE_W, SCENE_H);
	/* Keep the producer deterministic even after a prior pass suppressed
	 * rasterization, coverage or color accumulation without a GL error. */
	glDisable(GL_SCISSOR_TEST);
	glDisable(GL_DITHER);
	glDisable(GL_RASTERIZER_DISCARD);
	glDisable(GL_CULL_FACE);
	glDisable(GL_SAMPLE_MASK);
	glDisable(GL_SAMPLE_COVERAGE);
	glDisable(GL_SAMPLE_ALPHA_TO_COVERAGE);
	glDisable(GL_POLYGON_OFFSET_FILL);
	glDisable(GL_STENCIL_TEST);
	glDisable(GL_BLEND);
	glBlendEquation(GL_FUNC_ADD);
	glDepthRangef(0, 1);
	glEnable(GL_DEPTH_TEST);
	glDepthMask(GL_TRUE);
	glDepthFunc(GL_LESS);
	glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
	glClearDepthf(1);
	glClearColor(12.f/255.f, (20 + frame%40)/255.f, 35.f/255.f, 1);
	glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
	glBindVertexArray(s->vao);
	glUseProgram(s->mesh);
	const float t = (frame % 64) * 0.09817477f;
	/* Near geometry first. An unconditional overwrite fails in the overlap. */
	cube(s->mesh, .34f + .2f*sinf(t), -.45f + t,
	    (GLfloat[]){-.53f,.10f,-4.75f,.93f}, (GLfloat[]){.95f,.34f,.13f});
	cube(s->mesh, -.31f, .52f - t*.75f,
	    (GLfloat[]){.68f,-.08f,-6.8f,1.28f}, (GLfloat[]){.08f,.58f,.91f});
	glBindVertexArray(0);
	glDisable(GL_DEPTH_TEST);
	glUseProgram(s->flat);
	GLint rect = glGetUniformLocation(s->flat, "rect");
	GLint ink = glGetUniformLocation(s->flat, "ink");
	glUniform4f(rect, 50, 60, 160, 80);
	glUniform4f(ink, 1, 1, 1, 1);
	glDrawArrays(GL_TRIANGLES, 0, 3);
	glEnable(GL_BLEND);
	glBlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
	glUniform4f(rect, 360 + (frame%24)*17, 525, 900, 80);
	glUniform4f(ink, .15f, .94f, .61f, .5f);
	glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
	glDisable(GL_BLEND);
	glUseProgram(0);
	glBindFramebuffer(GL_DRAW_FRAMEBUFFER, s->resolve);
	glDrawBuffers(1, &attachment);
	glBlitFramebuffer(0,0,SCENE_W,SCENE_H,0,0,SCENE_W,SCENE_H,GL_COLOR_BUFFER_BIT,GL_NEAREST);
	glBindFramebuffer(GL_FRAMEBUFFER, 0);
	s->ready = glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE, 0);
	glFlush();
	if (!s->ready || glGetError() != GL_NO_ERROR)
		return -1;
	s->phase = SCENE_DRAWN;
	return 0;
}

int n150_scene_submit(struct n150_scene *s, struct n150_frame *f,
    struct n150_rotate *pass, bool top)
{
	if (!s || s->phase != SCENE_DRAWN || !f || f->phase != N150_FREE ||
	    s->display != eglGetCurrentDisplay() || f->context == s->producer ||
	    f->context != eglGetCurrentContext())
		return -1;
	int rc = n150_draw_image(f, pass, s->image, s->ready, false, top);
	if (f->phase == N150_FREE)
		return -1; /* rejected before queueing */
	s->phase = SCENE_HOLD;
	if ((f->phase != N150_RENDERING && f->phase != N150_DISCARDING) || !f->fence)
		return -1;
	s->loan = f;
	s->completion = f->fence;
	s->phase = SCENE_LOAN;
	return rc;
}

int n150_scene_poll(struct n150_scene *s)
{
	if (!s || s->phase != SCENE_LOAN || !s->loan ||
	    s->display != eglGetCurrentDisplay() || s->loan->context != eglGetCurrentContext())
		return -1;
	if (s->loan->fence != s->completion) {
		s->phase = SCENE_HOLD;
		return -1;
	}
	int rc = n150_poll(s->loan);
	if (rc == N150_PENDING)
		return rc;
	s->phase = SCENE_HOLD;
	if (rc != N150_COMPLETE && rc != N150_DROPPED)
		return -1;
	glDeleteSync(s->ready);
	if (glGetError() != GL_NO_ERROR)
		return -1;
	s->ready = s->completion = NULL;
	s->loan = NULL;
	s->phase = SCENE_IDLE;
	return rc;
}
