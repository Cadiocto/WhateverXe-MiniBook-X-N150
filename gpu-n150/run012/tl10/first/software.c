// SPDX-License-Identifier: MIT
// A separate software control, zero native surfaces and no device open.
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#include <stdbool.h>
#include <assert.h>

#if !defined(CHECK3_SOFTWARE) || defined(CHECK3_QUALIFICATION) || defined(NDEBUG)
#error Software-only assertion build required
#endif
extern void *eglGetPlatformDisplay(unsigned,void *,const intptr_t *);
extern unsigned eglInitialize(void *,int *,int *),eglBindAPI(unsigned);
extern unsigned eglChooseConfig(void *,const int *,void **,int,int *);
extern void *eglCreateContext(void *,void *,void *,const int *);
extern unsigned eglMakeCurrent(void *,void *,void *,void *),eglDestroyContext(void *,void *);
extern unsigned eglTerminate(void *);
extern const unsigned char *glGetString(unsigned);

#ifdef STALE_FIXTURE
// Observe the same mapping as the client. A previous fixed-pattern result
// is substituted for CPU inspection only, never for a hardware execution.
extern void *glMapBufferRange(unsigned,intptr_t,intptr_t,unsigned);
static void *old_output(unsigned target, intptr_t off, intptr_t len, unsigned access)
{
    static uint32_t old[3072];
    void *p = glMapBufferRange(target, off, len, access);
    assert(p && !off && len == sizeof old);
    for (unsigned j = 0; j < 3072; ++j)
        old[j] = 0xc93f7801u ^ (j * 0x3c6ef35fu);
    old[1535] ^= 0x9e3779b9u;
    return old;
}
#define glMapBufferRange old_output
#endif
#ifdef DEADLINE_FIXTURE
#include <time.h>
extern unsigned glClientWaitSync(void *,unsigned,uint64_t);
static int control_clock(clockid_t type, struct timespec *t)
{
    static unsigned calls;
    assert(type == CLOCK_MONOTONIC && calls < 3);
    *t = (struct timespec){ .tv_sec=10, .tv_nsec=50000000 * calls++ };
    return 0;
}
static unsigned control_wait(void *f, unsigned flags, uint64_t ns)
{
    assert(ns == 50000000);
    return glClientWaitSync(f, flags, ns);
}
#define clock_gettime control_clock
#define glClientWaitSync control_wait
#endif
#ifdef BASELINE
#include "../../tl06/first/guarded.c"
#else
#include "first.c"
#endif

int main(void)
{
    assert(getenv("LIBGL_ALWAYS_SOFTWARE") && !strcmp(getenv("LIBGL_ALWAYS_SOFTWARE"), "1"));
    assert(getenv("GALLIUM_DRIVER") && !strcmp(getenv("GALLIUM_DRIVER"), "llvmpipe"));
    void *d = eglGetPlatformDisplay(0x31dd, NULL, NULL);
    int major, minor, count;
    assert(d && eglInitialize(d, &major, &minor));
    assert(eglBindAPI(0x30a0));
    const int attrs[] = {0x3033,1,0x3040,0x40,0x3038};
    const int version[] = {0x3098,3,0x30fb,1,0x3038};
    void *cfg;
    assert(eglChooseConfig(d, attrs, &cfg, 1, &count) && count == 1);
    void *ctx = eglCreateContext(d, cfg, NULL, version);
    assert(ctx && eglMakeCurrent(d,NULL,NULL,ctx));
    const char *renderer = (const char *)glGetString(0x1f01);
    assert(renderer && !strncmp(renderer, "llvmpipe (", 10));
    printf("Control only, EGL %d.%d, %s\n", major, minor, renderer);
#ifdef BASELINE
    assert(!guarded_compute());
    puts("TL06 accepted stale bytes. No attempt binding.");
#else
    struct first_result r;
    int rc = first_check(&r);
    printf("TL10 id=%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32
        " rc=%d elapsed_ns=%" PRIu64 " mismatch=%u exact=%d executor=%d stop=%d cleanup=%d\n",
        r.id.word[0],r.id.word[1],r.id.word[2],r.id.word[3],
        rc, r.ns, r.mismatch, r.exact, r.executor, r.stopped, r.cleanup);
    assert(r.sent && r.control && !r.executor && !r.stopped && !r.cleanup);
#ifdef DEADLINE_FIXTURE
    assert(!r.timely && !r.exact && r.ns == FIRST_NS && rc == FIRST_DEADLINE);
    puts("Exactly 100 ms refused. Remaining wait budget verified.");
#elif defined(STALE_FIXTURE)
    assert(r.timely && rc == FIRST_DATA && !r.exact && r.mismatch);
    puts("TL10 rejected stale bytes.");
#else
    assert(r.timely && rc == FIRST_CONTROL && r.exact && !r.mismatch);
#endif
    struct first_result repeat;
    assert(first_check(&repeat) == FIRST_SPENT && !repeat.sent);
#endif
    assert(eglMakeCurrent(d,NULL,NULL,NULL));
    assert(eglDestroyContext(d,ctx) && eglTerminate(d));
}
