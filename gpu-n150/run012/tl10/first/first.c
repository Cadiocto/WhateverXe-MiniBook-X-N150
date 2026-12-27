// SPDX-License-Identifier: MIT
// Derived from RUN012/tl06/first/guarded.c. Dedicated, unshared, surfaceless
// GLES 3.1 context. No DRM command stream, window, new device or modeset.
#include "policy.h"
#if defined(CHECK3_QUALIFICATION) && defined(CHECK3_SOFTWARE)
#error Distinct artifacts required
#endif
#if defined(CHECK3_SOFTWARE) || defined(CHECK3_QUALIFICATION)
#include <stdatomic.h>
#include <time.h>
#include <unistd.h>
#if defined(CHECK3_QUALIFICATION) && (defined(__sun) || defined(CHECK3_SDK))
#include <EGL/egl.h>
#include <GLES3/gl31.h>
#else
#include "hostgl.h"

extern const unsigned char *glGetString(unsigned);
extern void glGenBuffers(int,unsigned *),glDeleteBuffers(int,const unsigned *);
extern void glBindBuffer(unsigned,unsigned),glBindBufferRange(unsigned,unsigned,unsigned,intptr_t,intptr_t);
extern void glBufferData(unsigned,intptr_t,const void *,unsigned);
extern void glDispatchCompute(unsigned,unsigned,unsigned),glMemoryBarrier(unsigned);
extern void *glFenceSync(unsigned,unsigned);
extern void glDeleteSync(void *);
extern unsigned glClientWaitSync(void *,unsigned,uint64_t);
extern void *glMapBufferRange(unsigned,intptr_t,intptr_t,unsigned);
extern unsigned char glUnmapBuffer(unsigned);
extern void *eglGetCurrentDisplay(void), *eglGetCurrentContext(void);
extern void *eglGetCurrentSurface(int);
extern int eglGetError(void);
extern unsigned eglQueryAPI(void);
#endif

enum { SSBO = 0x90d2 };

#ifdef CHECK3_QUALIFICATION
#include <sys/stat.h>
typedef void (*extension)(void);
extern extension eglGetProcAddress(const char *);

static bool
iris_node(void *d, uint64_t expected_dev)
{
    typedef const char *(*driver_fn)(void *);
    typedef unsigned (*device_fn)(void *,int,intptr_t *);
    typedef const char *(*query_fn)(void *,int);
    driver_fn driver = (driver_fn)eglGetProcAddress("eglGetDisplayDriverName");
    device_fn device = (device_fn)eglGetProcAddress("eglQueryDisplayAttribEXT");
    query_fn query = (query_fn)eglGetProcAddress("eglQueryDeviceStringEXT");
    intptr_t egl_dev = 0;
    struct stat s;
    if (!driver || !device || !query)
        return false;
    const char *name = driver(d);
    if (!name || strcmp(name,"iris") ||
        !device(d,0x322c,&egl_dev) || !egl_dev) /* EGL_DEVICE_EXT */
        return false;
    const char *path = query((void *)egl_dev,0x3377); /* EGL_DRM_RENDER_NODE_FILE_EXT */
    return path && path[0] == '/' && !stat(path,&s) &&
        S_ISCHR(s.st_mode) && (uint64_t)s.st_rdev == expected_dev;
}
#endif

static bool
context_ok(const struct first_ticket *t)
{
    void *d = eglGetCurrentDisplay();
    if (!d || !eglGetCurrentContext() || eglQueryAPI() != 0x30a0 ||
        eglGetCurrentSurface(0x3059) || eglGetCurrentSurface(0x305a) ||
        eglGetError() != 0x3000)  /* ES, EGL_DRAW / EGL_READ, EGL_SUCCESS */
        return false;
    const char *renderer = (const char *)glGetString(0x1f01);
    if (!renderer || glGetError())
        return false;
#ifdef CHECK3_SOFTWARE
    (void)t;
    return !strncmp(renderer,"llvmpipe (",10);
#else
    return !strncmp(renderer,"Mesa Intel(R) ",14) && iris_node(d,t->device) &&
        eglGetError() == 0x3000;
#endif
}

static bool
clock_ns(uint64_t *ns)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t) || t.tv_sec < 0 ||
        t.tv_nsec < 0 || t.tv_nsec >= 1000000000 ||
        (uint64_t)t.tv_sec > (UINT64_MAX - (uint64_t)t.tv_nsec) / 1000000000)
        return false;
    *ns = (uint64_t)t.tv_sec * 1000000000 + (uint64_t)t.tv_nsec;
    return true;
}

static enum first_status
once(struct first_result *r, const struct first_ticket *t)
{
    static const char *src =
        "#version 310 es\n"
        "layout(local_size_x=1) in;\n"
        "layout(std430,binding=0) buffer Sample { uint data[1024]; };\n"
        "void main(){data[511] ^= 0x9e3779b9u;}\n";
    if (!context_ok(t))
        return FIRST_CONTEXT;

    uint32_t input[FIRST_SIZE];
    unsigned shader = glCreateShader(0x91b9), prog = glCreateProgram(), b = 0;
    void *sync = NULL;
    int ok = 0;
    uint64_t start, now;
    enum first_status outcome = FIRST_GL;
    if (!shader || !prog)
        goto done;
    glShaderSource(shader,1,&src,NULL);
    glCompileShader(shader);
    glGetShaderiv(shader,GL_COMPILE_STATUS,&ok);
    if (!ok)
        goto done;
    glAttachShader(prog,shader);
    glLinkProgram(prog);
    glGetProgramiv(prog,GL_LINK_STATUS,&ok);
    if (!ok)
        goto done;

    for (unsigned j = 0; j < FIRST_SIZE; ++j)
        input[j] = seed_word(&r->id,j);
    glGenBuffers(1,&b);
    glBindBuffer(SSBO,b);
    glBufferData(SSBO,sizeof input,input,0x88e9);
    glBindBufferRange(SSBO,0,b,4096,4096);
    glUseProgram(prog);
    if (!b || glGetError())
        goto done;
#ifdef CHECK3_QUALIFICATION
    if (first_iris_bind(prog,b,&r->binding) ||
        !valid_binding(t,b,&r->binding) || !context_ok(t))
        return FIRST_ARM;
#endif
    outcome = FIRST_CLOCK;
    if (!clock_ns(&start))
        goto done;
    r->sent = true;
    glDispatchCompute(1,1,1);
    glMemoryBarrier(0x200); /* GL_BUFFER_UPDATE_BARRIER_BIT */
    sync = glFenceSync(0x9117,0);
    outcome = FIRST_GL;
    if (!sync || glGetError())
        goto done;
    outcome = FIRST_CLOCK;
    if (!clock_ns(&now) || now < start)
        goto done;
    r->ns = now - start;
    outcome = FIRST_DEADLINE;
    if (!on_time(start,now))
        goto done;
    /* Charge dispatch and fence creation against the same deadline. */
    uint64_t before_wait = now;
    unsigned state = glClientWaitSync(sync,1,FIRST_NS - r->ns);
    outcome = FIRST_CLOCK;
    if (!clock_ns(&now) || now < before_wait)
        goto done;
    r->ns = now - start;
    outcome = FIRST_DEADLINE;
    if (!on_time(start,now) || state == 0x911b)
        goto done;
    outcome = FIRST_GL;
    if ((state != 0x911a && state != 0x911c) || glGetError())
        goto done;
    r->timely = true;
#ifdef CHECK3_QUALIFICATION
    if (first_iris_submission(sync,&r->job) || first_rcs_retired(&r->witness) ||
        !valid_engine(&r->binding,&r->job,&r->witness) || !context_ok(t))
        return FIRST_PROVENANCE;
    r->executor = true;
#endif
    const uint32_t *p = glMapBufferRange(SSBO,0,sizeof input,1);
    if (!p || glGetError())
        goto done;
    r->mismatch = mismatches(&r->id,p);
    if (!glUnmapBuffer(SSBO) || glGetError())
        goto done;
    r->exact = !r->mismatch;
    outcome = !r->exact ? FIRST_DATA :
        (r->executor ? FIRST_COMPUTE_ONLY : FIRST_CONTROL);
done:
#ifdef CHECK3_SOFTWARE
    if (sync)
        glDeleteSync(sync);
    glBindBufferRange(SSBO,0,0,0,0);
    glBindBuffer(SSBO,0);
    glUseProgram(0);
    if (b)
        glDeleteBuffers(1,&b);
    if (prog)
        glDeleteProgram(prog);
    if (shader)
        glDeleteShader(shader);
    r->cleanup = glGetError() ? FIRST_GL : 0;
#endif
    /* For the qualification profile the independent owner controls the
     * entire context. Never release via GL here, even on a timeout. */
    return outcome;
}
#endif

enum first_status
first_check(struct first_result *r)
{
    if (!r)
        return FIRST_DISABLED;
    *r = (struct first_result){0};
#if !defined(CHECK3_QUALIFICATION) && !defined(CHECK3_SOFTWARE)
    return r->primary = FIRST_DISABLED;
#else
    static atomic_flag spent = ATOMIC_FLAG_INIT;
    if (atomic_flag_test_and_set(&spent))
        return r->primary = FIRST_SPENT;
    if (getentropy(r->id.word,sizeof r->id.word) || !valid_id(&r->id))
        return r->primary = FIRST_ENTROPY;
#ifdef CHECK3_SOFTWARE
    r->control = true;
    r->primary = once(r,NULL);
#else
    struct first_ticket t = {0};
    if (first_npe_begin(&r->id,&t))
        return r->primary = FIRST_OWNER;
    bool accepted = valid_ticket(&t,&r->id);
    r->primary = accepted ? once(r,&t) : FIRST_OWNER;
    /* Always end a transferred grant, including a malformed reply, with the
     * original id. No replay, no additional GL work while stopping. */
    int error = first_npe_end(&r->id,&r->stop);
    r->stopped = !error && accepted && valid_stop(&t,&r->stop);
    if (!r->stopped)
        r->cleanup = error ? error : FIRST_STOP;
#endif
    if (r->cleanup && (r->primary == FIRST_COMPUTE_ONLY || r->primary == FIRST_CONTROL))
        return FIRST_STOP;
    return r->primary;
#endif
}
