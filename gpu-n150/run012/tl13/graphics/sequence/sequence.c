// SPDX-License-Identifier: MIT
/* Linux CPU-only. Dedicated EGL display and one ES context, no native surface.
 * Check the rendered bytes separately from the result of the TL11 shader. */
#include "policy.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl31.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#if !defined(__linux__) || !defined(CHECK3_SOFTWARE) || defined(CHECK3_QUALIFICATION)
#error Linux software test only
#endif

#define REQUIRE(x) do { if (!(x)) { \
    fprintf(stderr,"sequence.c line %d failed: %s\n", __LINE__, #x); \
    exit(EXIT_FAILURE); } } while (0)
enum { W = 32, H = 24, SSBO = GL_SHADER_STORAGE_BUFFER,
    PAGE_BYTES = FIRST_PAGE * sizeof(uint32_t), BYTES = FIRST_SIZE * sizeof(uint32_t) };
_Static_assert(W*H*4 == FIRST_SIZE && FIRST_TARGET == 1535, "unexpected layout");
/* Produced from the exact TL11 client by check.sh. */
#include "tl11.inc"

static const char vs[] =
    "#version 310 es\n"
    "void main(){ vec2 p=vec2(gl_VertexID & 1,gl_VertexID >> 1);"
    " gl_Position=vec4(4.0*p-1.0,0.0,1.0); }\n";
static const char fs[] =
    "#version 310 es\n"
    "precision highp int;\n"
    "layout(location=0) out uvec4 color; uniform highp uvec4 trial;\n"
    "void main(){ uvec2 p=uvec2(gl_FragCoord.xy); uint i=4u*(32u*p.y+p.x);"
    " color=trial ^ 0xc93f7801u ^ ((i+uvec4(0u,1u,2u,3u))*0x3c6ef35fu); }\n";

static void attach(GLuint p, GLenum kind, const char *shader_src)
{
    char log[2048] = {0};
    GLuint s = glCreateShader(kind);
    REQUIRE(s);
    glShaderSource(s,1,&shader_src,NULL);
    glCompileShader(s);
    GLint ok = 0;
    glGetShaderiv(s,GL_COMPILE_STATUS,&ok);
    if (!ok) {
        glGetShaderInfoLog(s,sizeof log,NULL,log);
        fprintf(stderr,"%s\n",log);
    }
    REQUIRE(ok);
    glAttachShader(p,s);
    glDeleteShader(s);
}

static GLuint program(bool compute)
{
    GLuint p = glCreateProgram();
    REQUIRE(p);
    if (compute)
        attach(p,GL_COMPUTE_SHADER,src);
    else {
        attach(p,GL_VERTEX_SHADER,vs);
        attach(p,GL_FRAGMENT_SHADER,fs);
    }
    glLinkProgram(p);
    GLint ok = 0;
    glGetProgramiv(p,GL_LINK_STATUS,&ok);
    if (!ok) {
        char log[2048] = {0};
        glGetProgramInfoLog(p,sizeof log,NULL,log);
        fprintf(stderr,"%s\n",log);
    }
    REQUIRE(ok && glGetError()==GL_NO_ERROR);
    return p;
}

/* Negative controls in this standalone test executable only. */
extern GLenum __real_glClientWaitSync(GLsync,GLbitfield,GLuint64);
GLenum __wrap_glClientWaitSync(GLsync fence, GLbitfield flags, GLuint64 timeout)
{
    const char *fault = getenv("N150_SEQUENCE_FAULT");
    if (fault && !strcmp(fault,"timeout"))
        return GL_TIMEOUT_EXPIRED;
    return __real_glClientWaitSync(fence,flags,timeout);
}

static void wait_done(void)
{
    GLsync fence = glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);
    glFlush();
    REQUIRE(fence && glGetError()==GL_NO_ERROR);
    /* Host timeout only, not a CHECK-3 hardware deadline. */
    GLenum state = glClientWaitSync(fence,0,UINT64_C(1000000000));
    REQUIRE(state==GL_CONDITION_SATISFIED || state==GL_ALREADY_SIGNALED);
    glDeleteSync(fence);
    REQUIRE(glGetError()==GL_NO_ERROR);
}

static void snapshot(GLenum target, uint32_t *dst)
{
    const void *p = glMapBufferRange(target,0,BYTES,GL_MAP_READ_BIT);
    REQUIRE(p && glGetError()==GL_NO_ERROR);
    memcpy(dst,p,BYTES);
    REQUIRE(glUnmapBuffer(target) && glGetError()==GL_NO_ERROR);
}

static bool software(const char *s)
{
    return s && strncmp(s,"llvmpipe (",10)==0;
}

static bool setting(const char *key, const char *want)
{
    const char *s=getenv(key);
    return s && !strcmp(s,want);
}

int main(void)
{
    if (!setting("LIBGL_ALWAYS_SOFTWARE","1") || !setting("GALLIUM_DRIVER","llvmpipe") ||
        !setting("EGL_PLATFORM","surfaceless"))
        return 2;
    EGLDisplay d = eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA,NULL,NULL);
    EGLint major,minor,count;
    REQUIRE(d && eglInitialize(d,&major,&minor) && eglBindAPI(EGL_OPENGL_ES_API));
    const EGLint attr[]={ EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,
        EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_NONE };
    const EGLint version[]={ EGL_CONTEXT_MAJOR_VERSION,3,EGL_CONTEXT_MINOR_VERSION,1,EGL_NONE };
    EGLConfig cfg;
    REQUIRE(eglChooseConfig(d,attr,&cfg,1,&count) && count==1);
    EGLContext ctx = eglCreateContext(d,cfg,EGL_NO_CONTEXT,version);
    REQUIRE(ctx && eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,ctx));
    const char *renderer=(const char *)glGetString(GL_RENDERER);
    REQUIRE(!software("Mesa Intel(R)") && !software(NULL) && !software("softpipe"));
    if (setting("N150_SEQUENCE_FAULT","renderer"))
        renderer="softpipe";
    REQUIRE(software(renderer) && glGetError()==GL_NO_ERROR);
    printf("Software EGL %d.%d, %s, %s\n",major,minor,renderer,glGetString(GL_VERSION));

    const GLuint draw=program(false), compute=program(true);
    GLint loc=glGetUniformLocation(draw,"trial");
    REQUIRE(loc>=0);
    GLuint fbo, color, buf[2];
    glGenFramebuffers(1,&fbo);
    glBindFramebuffer(GL_FRAMEBUFFER,fbo);
    glGenRenderbuffers(1,&color);
    glBindRenderbuffer(GL_RENDERBUFFER,color);
    glRenderbufferStorage(GL_RENDERBUFFER,GL_RGBA32UI,W,H);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_RENDERBUFFER,color);
    REQUIRE(fbo && color && glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glViewport(0,0,W,H);
    glDisable(GL_DITHER);
    glReadBuffer(GL_COLOR_ATTACHMENT0);
    glGenBuffers(2,buf);
    REQUIRE(buf[0] && buf[1] && buf[0]!=buf[1]);
    glBindBuffer(GL_PIXEL_PACK_BUFFER,buf[0]);
    glBufferData(GL_PIXEL_PACK_BUFFER,BYTES,NULL,GL_DYNAMIC_COPY);
    glBindBuffer(GL_COPY_READ_BUFFER,buf[0]);
    glBindBuffer(GL_COPY_WRITE_BUFFER,buf[1]);
    glBufferData(GL_COPY_WRITE_BUFFER,BYTES,NULL,GL_DYNAMIC_READ);
    REQUIRE(glGetError()==GL_NO_ERROR);

    struct record {
        struct first_id id;
        uint32_t before[FIRST_SIZE], after[FIRST_SIZE];
    } records[4];
    _Static_assert(sizeof(struct record)==16+2*BYTES,"unexpected padding");
    const char *fault = getenv("N150_SEQUENCE_FAULT");
    for (unsigned frame=0; frame<4; ++frame) {
        struct record *r = records+frame;
        uint32_t *before=r->before, *after=r->after;
        REQUIRE(!getentropy(r->id.word,sizeof r->id.word) && valid_id(&r->id));
        struct first_id id=r->id;
        for (unsigned j=0; j<frame; ++j)
            REQUIRE(memcmp(&records[j].id,&id,sizeof id));
        REQUIRE(eglGetCurrentDisplay()==d && eglGetCurrentContext()==ctx &&
            eglGetCurrentSurface(EGL_DRAW)==EGL_NO_SURFACE &&
            eglGetCurrentSurface(EGL_READ)==EGL_NO_SURFACE);
        glUseProgram(draw);
        glUniform4uiv(loc,1,id.word);
        if (!frame || !fault || strcmp(fault,"render"))
            glDrawArrays(GL_TRIANGLES,0,3);
        /* The pixel pack buffer IS the 12 KiB compute buffer. Retain the
         * pre-dispatch bytes in a separate buffer without mapping either. */
        glReadPixels(0,0,W,H,GL_RGBA_INTEGER,GL_UNSIGNED_INT,NULL);
        glCopyBufferSubData(GL_COPY_READ_BUFFER,GL_COPY_WRITE_BUFFER,0,0,BYTES);
        glMemoryBarrier(GL_SHADER_STORAGE_BARRIER_BIT | GL_BUFFER_UPDATE_BARRIER_BIT);
        glUseProgram(compute);
        glBindBufferRange(SSBO,0,buf[0],PAGE_BYTES,PAGE_BYTES);
        if (fault && !strcmp(fault,"binding"))
            glBindBuffer(SSBO,buf[1]);
        REQUIRE(bound(d,ctx,compute,buf[0]));
        if (!fault || strcmp(fault,"compute"))
            glDispatchCompute(1,1,1);
        glMemoryBarrier(GL_BUFFER_UPDATE_BARRIER_BIT | GL_PIXEL_BUFFER_BARRIER_BIT);
        wait_done();
        REQUIRE(bound(d,ctx,compute,buf[0]));
        snapshot(GL_COPY_WRITE_BUFFER,before);
        snapshot(SSBO,after);
        REQUIRE(bound(d,ctx,compute,buf[0]));
        if (frame && fault && !strcmp(fault,"stale"))
            memcpy(after,records[frame-1].after,BYTES);
        for (unsigned i=0; i<FIRST_SIZE; ++i)
            REQUIRE(before[i]==seed_word(&id,i));
        REQUIRE(!mismatches(&id,after));
        for (unsigned i=0; i<FIRST_SIZE; ++i)
            REQUIRE((before[i]^after[i])==(i==FIRST_TARGET ? UINT32_C(0x9e3779b9) : 0));
        for (unsigned j=0; j<frame; ++j)
            REQUIRE(mismatches(&id,records[j].after));
    }
    glUseProgram(0);
    glDeleteProgram(draw);
    glDeleteProgram(compute);
    glDeleteBuffers(2,buf);
    glDeleteFramebuffers(1,&fbo);
    glDeleteRenderbuffers(1,&color);
    REQUIRE(glGetError()==GL_NO_ERROR);
    REQUIRE(eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    REQUIRE(eglDestroyContext(d,ctx) && eglTerminate(d));
    FILE *out=fopen("sequence.bin","wbx");
    REQUIRE(out && fwrite(records,1,sizeof records,out)==sizeof records && !fclose(out));
    puts("4 render -> compute pairs in one EGL context, 32x24 RGBA32UI -> 12288 bytes.");
    puts("SSBO offset 4096, size 4096. XOR 0x9e3779b9 at 1535 only. All 3071 other words intact.");
    puts("Linux llvmpipe only. No Iris, RCS0, device ownership or physical result.");
    return 0;
}
