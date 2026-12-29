/* SPDX-License-Identifier: MIT
 * CPU-only negative qualification test. The actual GL consumer and Iris
 * observer are linked directly. A no-op fixture captures, never executes,
 * one batch. No JOB, RETIRED, STOP or data evidence is produced. */
#if !defined(CHECK3_FIXTURE) || defined(NDEBUG) || !defined(__linux__)
#error "CPU-only CHECK-3 fixture"
#endif
#include <assert.h>
#include <dlfcn.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl31.h>
#include "first.h"
#include "check3_session.h"
static unsigned (*snapshot)(unsigned,unsigned,unsigned,FILE *);
static int (*same_open)(int,int);
static int (*open_finish)(void);
static EGLDisplay owner_display;
static EGLContext owner_context;
static struct n150_check3_session s;
static unsigned ctx_id,gem,job_count,ends;
static struct stat node;
static FILE *record;
static int begin(void *owner, const uint32_t nonce[4], uint32_t ctx, struct n150_c3_grant *g)
{
    assert(owner == &s && (nonce[0]|nonce[1]|nonce[2]|nonce[3]) && ctx);
    ctx_id = ctx;
    *g = (struct n150_c3_grant){
        .owner=1, .generation=2, .context=3, .domain=4, .console=5,
        .device=node.st_rdev, .bdf=0x10, .vendor=0x8086, .product=0x46d4,
        .subvendor=0x1e50, .subproduct=0x8039, .flags=N150_C3_GRANT_OK
    };
    return 0;
}
static int bind_gem(void *owner, uint32_t handle, struct n150_c3_binding *b)
{
    assert(owner == &s && handle && !gem);
    gem = handle;
    *b=(struct n150_c3_binding){.gem=17,.arm=19,.bytes=12288,.offset=4096,.range=4096};
    return 0;
}
static int job(void *owner, uint32_t syncobj, struct n150_c3_job *j)
{
    assert(owner == &s && j && !job_count++ && syncobj && ctx_id && gem && record);
    assert(snapshot(ctx_id, gem, syncobj, record) == 1);
    fprintf(stderr, "CPU shim matched context=%u target=%u signal=%u. JOB denied.\n",
            ctx_id,gem,syncobj);
    return -ENODATA;
}
static int retired(void *owner, struct n150_c3_job *j, struct n150_c3_engine *e)
{
    (void)owner; (void)j; (void)e;
    abort();
}
static int end(void *owner, struct n150_c3_stop *stop)
{
    assert(owner == &s && stop && !ends++);
    return -ENODATA;
}
static const struct n150_check3_ops ops={begin,bind_gem,job,retired,end};
int __wrap_ioctl(int descriptor, unsigned long command, ...)
{
    assert(descriptor >= 3 && command == DRM_IOCTL_I915_N150_CHECK3);
    va_list ap;
    va_start(ap,command);
    struct n150_check3_frame *m=va_arg(ap,struct n150_check3_frame *);
    va_end(ap);
    assert(eglGetCurrentDisplay()==owner_display && eglGetCurrentContext()==owner_context);
    unsigned op=m->op;
    if (!same_open(descriptor, op==N150_C3_BEGIN)) {
        open_finish();
        abort();
    }
    fprintf(stderr,"TL13_OPEN op=%u same=1 current=1\n",m->op);
    int err=n150_check3_dispatch(&s,m,&ops,&s);
    if (op==N150_C3_END || (op==N150_C3_BEGIN && err))
        assert(open_finish());
    fprintf(stderr,"CPU shim op=%u err=%d\n",m->op,err);
    if (!err) return 0;
    errno=-err;
    return -1;
}
int main(int argc, char **argv)
{
    same_open=dlsym(RTLD_DEFAULT,"n150_shim_same_open");
    open_finish=dlsym(RTLD_DEFAULT,"n150_shim_open_finish");
    assert(open_finish && !open_finish());
    assert(same_open && !same_open(-1,0));
    snapshot=dlsym(RTLD_DEFAULT,"n150_shim_snapshot");
    assert(snapshot && !snapshot(0,0,0,NULL));
    assert(!stat("/dev/dri/renderD128",&node) && S_ISCHR(node.st_mode));
    EGLDisplay display=eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA,NULL,NULL);
    EGLint major,minor,count;
    assert(display && eglInitialize(display,&major,&minor));
    assert(eglBindAPI(EGL_OPENGL_ES_API));
    const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_NONE};
    const EGLint ver[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_CONTEXT_MINOR_VERSION,1,EGL_NONE};
    EGLConfig cfg;
    assert(eglChooseConfig(display,attr,&cfg,1,&count) && count == 1);
    EGLContext ctx=eglCreateContext(display,cfg,NULL,ver);
    assert(ctx && eglMakeCurrent(display,NULL,NULL,ctx));
    owner_display=display;
    owner_context=ctx;
    const char *renderer=(const char *)glGetString(GL_RENDERER);
    fprintf(stderr,"CPU shim EGL %d.%d renderer %s\n",major,minor,renderer);
    assert(renderer && !strncmp(renderer,"Mesa Intel(R) ",14));
    assert(!snapshot(0,0,0,NULL));
#ifdef CHECK3_SMOKE
    (void)argv; (void)argc;
    return 0;
#else
    assert(argc==2);
    int fail=!!getenv("N150_SHIM_FAIL");
    if (!fail) {
        record=fopen(argv[1],"wbx");
        assert(record);
    }
    struct first_result result;
    int primary=first_check(&result);
    fprintf(stderr,"CPU shim client primary=%d provider=%d cleanup=%d sent=%u jobs=%u ends=%u\n",
           primary,result.provider_error,result.cleanup,result.sent,job_count,ends);
    if (record) assert(!fclose(record));
    assert(!result.executor && !result.stopped && !result.exact);
    assert(primary==FIRST_PROVENANCE && result.sent && ends==1 && result.cleanup==ENODATA);
    assert(result.provider_error == (fail ? EPERM : ENODATA));
    assert(job_count == (unsigned)!fail && snapshot(0,0,0,NULL)==1);
    assert(!open_finish());
    assert(first_check(&result)==FIRST_SPENT && snapshot(0,0,0,NULL)==1);
    return 0;
#endif
}
