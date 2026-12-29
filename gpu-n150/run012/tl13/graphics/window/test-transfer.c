// SPDX-License-Identifier: MIT
#include "probe.h"
#include "oracle.h"
#include "transfer.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static struct n150_pixels desktop, panel;
static unsigned sends, waits, returns, timeouts, destroys, reject_wait, reject_return;
static EGLContext producer, consumer;
static EGLSync sent, returned;

/* Count the real calls. Force one pending result per return before asking
 * Mesa. Once, refuse the wait to exercise HOLD using a disposable process. */
extern EGLSync __real_eglCreateSync(EGLDisplay, EGLenum, const EGLAttrib *);
EGLSync __wrap_eglCreateSync(EGLDisplay d, EGLenum type, const EGLAttrib *a)
{
    assert(type == EGL_SYNC_FENCE && !a);
    EGLSync sync = __real_eglCreateSync(d, type, a);
    assert(sync);
    if (eglGetCurrentContext() == producer) {
        assert(!sent && !returned);
        sent = sync;
        ++sends;
    } else {
        assert(eglGetCurrentContext() == consumer && sent && !returned);
        returned = sync;
        ++returns;
    }
    return sync;
}

extern EGLBoolean __real_eglWaitSync(EGLDisplay, EGLSync, EGLint);
EGLBoolean __wrap_eglWaitSync(EGLDisplay d, EGLSync sync, EGLint flags)
{
    assert(eglGetCurrentContext() == consumer && sync == sent && !flags);
    if (reject_wait)
        return EGL_FALSE;
    ++waits;
    return __real_eglWaitSync(d, sync, flags);
}

extern EGLint __real_eglClientWaitSync(EGLDisplay, EGLSync, EGLint, EGLTime);
EGLint __wrap_eglClientWaitSync(EGLDisplay d, EGLSync sync, EGLint flags, EGLTime timeout)
{
    assert(eglGetCurrentContext() == producer && sync == returned && !flags && !timeout);
    if (timeouts < returns) {
        ++timeouts;
        return EGL_TIMEOUT_EXPIRED;
    }
    if (reject_return)
        return EGL_FALSE;
    return __real_eglClientWaitSync(d, sync, flags, timeout);
}

extern EGLBoolean __real_eglDestroySync(EGLDisplay, EGLSync);
EGLBoolean __wrap_eglDestroySync(EGLDisplay d, EGLSync sync)
{
    assert(eglGetCurrentContext() == producer && sync);
    if (returned) {
        assert(sync == returned);
        returned = EGL_NO_SYNC;
    } else {
        assert(sync == sent);
        sent = EGL_NO_SYNC;
    }
    ++destroys;
    return __real_eglDestroySync(d, sync);
}

static void bind(EGLDisplay d, EGLContext c)
{
    assert(eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, c));
    assert(glGetError() == GL_NO_ERROR);
}

static void readback(GLuint fb, int w, int h, struct n150_pixels *p)
{
    glBindFramebuffer(GL_READ_FRAMEBUFFER, fb);
    assert(glCheckFramebufferStatus(GL_READ_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
    glReadBuffer(GL_COLOR_ATTACHMENT0);
    glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,p->rgba);
    glBindFramebuffer(GL_READ_FRAMEBUFFER,0);
    assert(glGetError() == GL_NO_ERROR);
}

static void pause_poll(void)
{
    nanosleep(&(struct timespec){0,1000000}, NULL);
}

void n150_blit_qualify(struct n150_canvas *c)
{
    /* The existing dual-output fixture owns the consumer. Borrow its
     * rotation pass while the canvas is paused, with both outputs free. */
    assert(c->phase == CANVAS_PAUSED);
    reject_wait = getenv("N150_TEST_REFUSE_WAIT") != NULL;
    reject_return = getenv("N150_TEST_REFUSE_RETURN") != NULL;
    assert(!reject_return || !reject_wait);
    EGLDisplay d = c->display;
    consumer = c->context;
    EGLConfig cfg;
    EGLint config_id, count;
    assert(eglQueryContext(d,consumer,EGL_CONFIG_ID,&config_id));
    const EGLint attr[] = { EGL_CONFIG_ID, config_id, EGL_NONE };
    const EGLint ver[] = { EGL_CONTEXT_MAJOR_VERSION,3,EGL_CONTEXT_MINOR_VERSION,1,EGL_NONE };
    assert(eglChooseConfig(d,attr,&cfg,1,&count) && count == 1);
    producer = eglCreateContext(d,cfg,EGL_NO_CONTEXT,ver);
    assert(producer && producer != consumer);
    bind(d,producer);
    struct n150_scene scene = {0};
    struct n150_transfer t = {0};
    assert(!n150_scene_init(&scene));
    GLint width;
    glBindTexture(GL_TEXTURE_2D,scene.texture);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&width);
    assert(width == SCENE_W);
    glBindTexture(GL_TEXTURE_2D,0);
    bind(d,consumer);
    /* llvmpipe reuses the same GLuint. A lookup alone would silently name
     * an output instead of the resolved scene. No foreign GLsync call. */
    if (glIsTexture(scene.texture)) {
        glBindTexture(GL_TEXTURE_2D,scene.texture);
        glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&width);
        glBindTexture(GL_TEXTURE_2D,0);
        printf("GL name %u, producer width %d, consumer width %d.\n",
            scene.texture, SCENE_W, width);
    } else {
        puts("Producer texture absent in the consumer namespace.");
    }
    /* Leave this independent of GLuint allocation policy. */
    assert(glGetError() == GL_NO_ERROR);
    unsigned verified = 0, drops = 0;
    for (unsigned i = 0; i < 14; ++i) {
        const uint64_t id = i+1;
        const bool top = (i%4) < 2;
        const bool drop = i == 0 || i == 7;
        unsigned index = 5*i;
        struct n150_frame *f = c->frame[i%2];
        bind(d,producer);
        assert(!n150_scene_draw(&scene,index));
        assert(n150_transfer_send(&t,id-1,&scene,f) < 0);
        assert(!n150_transfer_send(&t,id,&scene,f) && t.phase == TX_SENT);
        assert(n150_transfer_send(&t,id+1,&scene,f) < 0);
        assert(n150_transfer_draw(&t,id,&c->pass,top) < 0);
        assert(n150_scene_draw(&scene,index+1) < 0 && n150_scene_fini(&scene) < 0);
        bind(d,consumer);
        assert(n150_transfer_draw(&t,id-1,&c->pass,top) < 0);
        assert(n150_transfer_draw(&t,id,NULL,top) < 0 && t.phase == TX_SENT);
        if (reject_wait) {
            assert(n150_transfer_draw(&t,id,&c->pass,top) < 0);
            assert(t.phase == TX_HOLD && scene.phase == SCENE_HOLD && !f->fence);
            assert(!waits && !returns && !destroys && !t.acquired);
            bind(d,producer);
            assert(n150_transfer_retire(&t,id) < 0 && n150_scene_draw(&scene,index) < 0);
            puts("Rejected EGL wait: no import, output, producer reuse or release. HOLD.");
            fflush(stdout);
            _Exit(42);
        }
        assert(!n150_transfer_draw(&t,id,&c->pass,top) && t.phase == TX_BUSY);
        assert(n150_transfer_draw(&t,id,&c->pass,top) < 0);
        assert(n150_transfer_poll(&t,id-1) < 0);
        if (drop)
            assert(n150_discard(f) == 1);
        bind(d,producer);
        assert(n150_transfer_poll(&t,id) < 0 && n150_transfer_retire(&t,id) < 0);
        assert(n150_scene_draw(&scene,index) < 0);
        bind(d,consumer);
        int rc;
        while ((rc=n150_transfer_poll(&t,id)) == N150_PENDING)
            pause_poll();
        assert(rc == (drop ? N150_DROPPED : N150_COMPLETE) && t.phase == TX_DONE);
        assert(!f->src_fb && !f->src_rb && !f->fence);
        assert(n150_transfer_retire(&t,id) < 0 && n150_transfer_poll(&t,id) < 0);
        bind(d,producer);
        assert(n150_transfer_retire(&t,id-1) < 0);
        assert(n150_transfer_retire(&t,id) == N150_PENDING);
        assert(n150_scene_draw(&scene,index) < 0 && t.phase == TX_DONE);
        if (reject_return) {
            assert(n150_transfer_retire(&t,id) < 0 && t.phase == TX_HOLD);
            assert(scene.phase == SCENE_HOLD && scene.ready && t.returned && t.ready);
            assert(sends == 1 && waits == 1 && returns == 1 && !destroys);
            assert(n150_transfer_retire(&t,id) < 0 && n150_scene_draw(&scene,index) < 0);
            puts("Rejected EGL return: cancellation does not permit producer reuse. HOLD.");
            fflush(stdout);
            _Exit(43);
        }
        int retired;
        while ((retired=n150_transfer_retire(&t,id)) == N150_PENDING)
            pause_poll();
        assert(retired == rc && t.phase == TX_EMPTY && t.serial == id);
        assert(n150_transfer_retire(&t,id) < 0 && scene.phase == SCENE_IDLE);
        assert(!scene.ready && !sent && !returned);
        if (drop) {
            assert(f->phase == N150_FREE);
            ++drops;
            continue;
        }
        readback(scene.resolve,SCENE_W,SCENE_H,&desktop);
        bind(d,consumer);
        assert(f->phase == N150_READY);
        readback(f->write_fb,SCENE_H,SCENE_W,&panel);
        struct n150_counts sums;
        assert(!n150_verify_pixels(&scene,index,top,&desktop,&panel,&sums));
        ++verified;
        assert(!n150_discard(f));
    }
    assert(verified == 12 && drops == 2 && sends == 14 && waits == sends &&
           returns == sends && timeouts == sends && destroys == 2*sends);
    bind(d,producer);
    assert(!n150_scene_fini(&scene));
    bind(d,consumer);
    assert(eglDestroyContext(d,producer));
    printf("EGLImage: %u sends, %u waits, %u returns, %u forced pending, %u EGL sync destroys.\n",
        sends,waits,returns,timeouts,destroys);
    printf("%u rotated scenes, %u RGBA comparisons, 4x MSAA, depth, alpha, %u queued drops.\n",
        verified,verified*SCENE_W*SCENE_H,drops);
}
