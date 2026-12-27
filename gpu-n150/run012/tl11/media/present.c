// SPDX-License-Identifier: MIT
/* VPP dma-buf -> Iris EGLImage -> TL11 rotation -> checked X Present.
 * Never open a device, acquire DRM master, attach a driver or change modes. */
#include "present.h"
#include <errno.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/resource.h>

#ifdef N150_HOST_ADAPTER
#define GL_RENDERER 0x1f01
#define XCB_PRESENT_OPTION_COPY 2
#define XCB_PRESENT_EVENT_MASK_COMPLETE_NOTIFY 2
#define XCB_PRESENT_COMPLETE_NOTIFY 1
#define XCB_PRESENT_COMPLETE_KIND_PIXMAP 0
#define XCB_PRESENT_COMPLETE_MODE_COPY 0
#define XCB_PRESENT_COMPLETE_MODE_SKIP 2
#define XCB_PRESENT_COMPLETE_MODE_SUBOPTIMAL_COPY 3
typedef struct {
    uint8_t response_type,extension;
    uint16_t sequence;
    uint32_t length;
    uint16_t event_type;
    uint8_t kind,mode;
    uint32_t event,window,serial;
    uint64_t ust;
    uint32_t full_sequence;
    uint64_t msc;
} __attribute__((packed)) xcb_present_complete_notify_event_t;
struct gbm_device;
extern struct gbm_device *gbm_bo_get_device(struct gbm_bo *);
extern int gbm_device_get_fd(struct gbm_device *);
struct xcb_extension_t;
extern struct xcb_extension_t xcb_present_id;
typedef struct { uint8_t response, pad; uint16_t sequence; uint32_t length;
    uint8_t present, major_opcode, first_event, first_error; } xcb_query_extension_reply_t;
extern const xcb_query_extension_reply_t *xcb_get_extension_data(xcb_connection_t *,
    struct xcb_extension_t *);
extern void *xcb_register_for_special_xge(xcb_connection_t *,struct xcb_extension_t *,
    uint32_t,uint32_t *);
extern void *xcb_poll_for_special_event(xcb_connection_t *,void *);
extern void xcb_unregister_for_special_event(xcb_connection_t *,void *);
#endif

_Static_assert(sizeof(xcb_present_complete_notify_event_t)==44,"XCB Present Complete");

static int64_t
now_us(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC,&ts))
        return -1;
    return ts.tv_sec*INT64_C(1000000)+ts.tv_nsec/1000;
}

static int64_t
cpu_us(void)
{
    struct rusage r;
    if (getrusage(RUSAGE_SELF,&r))
        return -1;
    return (r.ru_utime.tv_sec+r.ru_stime.tv_sec)*INT64_C(1000000)+
        r.ru_utime.tv_usec+r.ru_stime.tv_usec;
}

static int
pause_until(int64_t start)
{
    int64_t now=now_us();
    if (start<0 || now<start || now-start>2000000)
        return -1;
    struct timespec t={0,500000};
    return nanosleep(&t,NULL) && errno!=EINTR ? -1 : 0;
}

static int
has(const char *extensions, const char *name)
{
    size_t n=strlen(name);
    if (!extensions)
        return 0;
    for (const char *p=extensions;(p=strstr(p,name));p+=n)
        if ((p==extensions || p[-1]==' ') && (!p[n] || p[n]==' '))
            return 1;
    return 0;
}

static int
current(struct n150_frame *f)
{
    return f && f->connection && !xcb_connection_has_error(f->connection) &&
        f->context && f->context==eglGetCurrentContext() &&
        f->display && f->display==eglGetCurrentDisplay();
}

static void
bind_screen(struct n150_screen *s)
{
    struct n150_frame *f=s->frame;
    struct n150_rotate *p=s->pass;
    s->bound=(struct n150_video_binding){
        .owner=s,.frame=f,.pass=p,.events=s->events,.opcode=s->opcode,
        .connection=f->connection,.selector=f->selector,.window=f->window,
        .pixmap=f->pixmap,.serial=f->serial,.bo=f->bo,.display=f->display,
        .context=f->context,.target=f->target,.staging=f->staging,.read_fb=f->read_fb,
        .write_fb=f->write_fb,.rb=f->rb,.program=p->program,.fbo=p->fbo,
        .orientation=p->orientation,.audio_clock=s->audio_clock,.audio=s->audio
    };
}

static int
select_events(struct n150_frame *f, int complete)
{
    uint32_t mask=XCB_PRESENT_EVENT_MASK_IDLE_NOTIFY;
    if (complete)
        mask|=XCB_PRESENT_EVENT_MASK_COMPLETE_NOTIFY;
    xcb_void_cookie_t cookie=xcb_present_select_input_checked(f->connection,
        f->selector,f->window,mask);
    if (!cookie.sequence || xcb_connection_has_error(f->connection))
        return -1;
    xcb_generic_error_t *error=xcb_request_check(f->connection,cookie);
    int rc=error || xcb_connection_has_error(f->connection) ? -1 : 0;
    free(error);
    return rc;
}

int
n150_video_begin(struct n150_screen *s, struct n150_frame *f, struct n150_rotate *pass,
    int (*audio_clock)(void *,int64_t *), void *audio)
{
    if (!s || s->sampling || s->bound.owner || s->events || s->input || !current(f) ||
        f->phase!=N150_FREE || f->fence || !f->bo || !f->selector || !f->window ||
        !f->pixmap || f->serial==UINT32_MAX || !f->image || f->image!=f->target ||
        !f->staging || !f->read_fb || !f->write_fb || !f->rb ||
        !pass || !pass->program || !pass->fbo)
        return -1;
    struct gbm_device *bo_device=gbm_bo_get_device(f->bo);
    if (!bo_device || n150_video_device(gbm_device_get_fd(bo_device)))
        return -1;
    const char *extensions=eglQueryString(f->display,EGL_EXTENSIONS);
    typedef const char *(*driver_fn)(EGLDisplay);
    driver_fn query=(driver_fn)eglGetProcAddress("eglGetDisplayDriverName");
    if (!has(extensions,"EGL_EXT_image_dma_buf_import") ||
        !has(extensions,"EGL_EXT_image_dma_buf_import_modifiers") ||
        !has(extensions,"EGL_MESA_query_driver") || !query ||
        !eglGetProcAddress("eglDestroyImageKHR"))
        return -1;
    const char *driver=query(f->display);
    const char *renderer=(const char *)glGetString(GL_RENDERER);
    if (!driver || strcmp(driver,"iris") || !renderer || !strstr(renderer,"Intel") ||
        glGetError()!=GL_NO_ERROR)
        return -1;
    const xcb_query_extension_reply_t *reply=xcb_get_extension_data(f->connection,&xcb_present_id);
    if (!reply || !reply->present || !reply->major_opcode)
        return -1;
    *s=(struct n150_screen){.frame=f,.pass=pass,.opcode=reply->major_opcode,
                            .audio_clock=audio_clock,.audio=audio,
                            .wall_us=now_us(),.cpu_us=cpu_us()};
    if (s->wall_us<0 || s->cpu_us<0)
        return -1;
    s->events=xcb_register_for_special_xge(f->connection,&xcb_present_id,
                                         f->selector,&s->event_stamp);
    if (!s->events)
        return -1;
    if (select_events(f,1)) {
        xcb_unregister_for_special_event(f->connection,s->events);
        s->events=NULL;
        return -1;
    }
    bind_screen(s);
    return 0;
}

static int
release_input(struct n150_screen *s)
{
    if (s->input) {
        PFNEGLDESTROYIMAGEKHRPROC destroy=(PFNEGLDESTROYIMAGEKHRPROC)
            eglGetProcAddress("eglDestroyImageKHR");
        if (!destroy || !destroy(s->frame->display,s->input))
            return -1;
        s->input=NULL;
    }
    return 0;
}

/* Idle can precede Complete for a copy. Only Idle permits reuse. Complete
 * reports the outcome and the server clock, not a physical panel scan. */
static int
observe(struct n150_screen *s, const void *event)
{
    struct n150_frame *f=s->frame;
    if (n150_idle(f,f->connection,s->opcode,event)) {
        s->idle++;
        return 1;
    }
    const xcb_present_complete_notify_event_t *e=event;
    if (!e || e->response_type!=35 || e->extension!=s->opcode ||
        e->event_type!=XCB_PRESENT_COMPLETE_NOTIFY || e->length!=2 ||
        e->event!=f->selector || e->window!=f->window || e->serial!=f->serial ||
        e->kind!=XCB_PRESENT_COMPLETE_KIND_PIXMAP || s->completed>=s->submitted)
        return 0;
    if (e->mode==XCB_PRESENT_COMPLETE_MODE_SKIP) {
        s->skipped++;
    } else {
        if (e->mode!=XCB_PRESENT_COMPLETE_MODE_COPY &&
            e->mode!=XCB_PRESENT_COMPLETE_MODE_SUBOPTIMAL_COPY)
            return 0;
        if (s->completed==s->skipped) {
            s->first_ust=e->ust;
            s->first_msc=e->msc;
        }
        s->last_ust=e->ust;
        s->last_msc=e->msc;
    }
    s->completed++;
    return 1;
}

/* Cancel only local, unpresented work. The server alone can retire a pixmap. */
static int
drain(struct n150_screen *s)
{
    if (!n150_screen_bound(s) || !current(s->frame))
        return -1;
    struct n150_frame *f=s->frame;
    int64_t start=now_us();
    if (f->phase==N150_RENDERING || f->phase==N150_READY)
        if (n150_discard(f)<0)
            return -1;
    while (f->phase==N150_DISCARDING) {
        int result=n150_poll(f);
        if (result==N150_DROPPED)
            break;
        if (result!=N150_PENDING || pause_until(start))
            return -1;
    }
    while (f->phase==N150_PRESENT || s->completed<s->submitted) {
        void *event=xcb_poll_for_special_event(f->connection,s->events);
        if (event) {
            int ok=observe(s,event);
            free(event);
            if (!ok)
                return -1;
        } else if (xcb_connection_has_error(f->connection) || pause_until(start)) {
            return -1;
        }
    }
    if (f->phase!=N150_FREE || s->idle!=s->submitted || s->completed!=s->submitted)
        return -1;
    return release_input(s);
}

int
n150_video_finish(struct n150_screen *s)
{
    if (!s || drain(s))
        return -1;
    int64_t now=now_us(),cpu=cpu_us();
    if (now<s->wall_us || cpu<s->cpu_us || select_events(s->frame,0))
        return -1;
    xcb_unregister_for_special_event(s->frame->connection,s->events);
    s->events=NULL;
    s->bound=(struct n150_video_binding){0};
    s->wall_us=now-s->wall_us;
    s->cpu_us=cpu-s->cpu_us;
    return 0;
}

static int
pace(struct n150_screen *s, int64_t pts)
{
    int64_t progress=now_us();
    if (progress<0)
        return -1;
    if (!s->submitted) {
        s->start_us=progress;
        s->first_pts=pts;
    }
    for (;;) {
        int64_t clock, goal=pts;
        int64_t now=now_us();
        if (now<progress)
            return -1;
        if (s->audio_clock) {
            int64_t previous=s->last_audio_us;
            if (n150_audio_sample(s,&clock))
                return -1;
            if (clock>previous)
                progress=now;
            /* A sparse VFR stream may have a long gap. Only an external
             * clock that stopped advancing is subject to the watchdog. */
            if (clock<goal && now-progress>=2000000)
                return -1;
        } else {
            if (now<s->start_us)
                return -1;
            clock=now-s->start_us;
            goal-=s->first_pts;
        }
        if (clock>=goal) {
            if (clock-goal>s->max_late_us)
                s->max_late_us=clock-goal;
            return 0;
        }
        int64_t wait=goal-clock;
        if (s->audio_clock && wait>10000)
            wait=10000;
        if (wait>500000)
            wait=500000;
        struct timespec t={0,wait*1000};
        if (nanosleep(&t,NULL) && errno!=EINTR)
            return -1;
    }
}

/* n150_present permits flipping. With one BO that may hold the pixmap
 * until a replacement is presented, preventing both reuse and final Idle.
 * Keep the same geometry and ownership checks, request a vblank copy. */
static int
present_copy(struct n150_screen *s, int64_t pts)
{
    if (!n150_screen_bound(s) || !current(s->frame))
        return -1;
    struct n150_frame *f=s->frame;
    xcb_connection_t *c=f->connection;
    if (f->phase!=N150_READY || !c || !f->selector || !f->window || !f->pixmap ||
        f->serial==UINT32_MAX || f->fence)
        return -1;
    xcb_generic_error_t *error=NULL;
    xcb_get_geometry_reply_t *g=xcb_get_geometry_reply(c,xcb_get_geometry(c,f->window),&error);
    int ok=!error && g && g->width==1200 && g->height==1920 && g->depth==24 &&
        !xcb_connection_has_error(c);
    free(error);
    free(g);
    if (!ok)
        return -1;
    /* VPP, the GL fence and XGetGeometry can outlast the current
     * picture. Cancel only a completed local frame, never a pixmap
     * already owned by X. Keep the final frame even if it is late. */
    if (s->audio_clock) {
        int64_t clock;
        if ((s->next_pts && s->next_pts<=pts) || n150_audio_sample(s,&clock) ||
            clock<pts || !n150_screen_bound(s) || !current(f) ||
            f->phase!=N150_READY || f->fence)
            return -1;
        if (clock-pts>s->max_late_us)
            s->max_late_us=clock-pts;
        if (s->next_pts && clock>=s->next_pts) {
            if (n150_discard(f))
                return -1;
            s->dropped_ready++;
            return 0;
        }
    } else if (s->next_pts)
        return -1;
    f->phase=N150_HOLD;
    /* A rejected request still consumes this serial. Never reuse it. */
    s->bound.serial=++f->serial;
    xcb_void_cookie_t cookie=xcb_present_pixmap_checked(c,f->window,f->pixmap,
        f->serial,0,0,0,0,0,0,0,XCB_PRESENT_OPTION_COPY,0,0,0,0,NULL);
    if (!cookie.sequence || xcb_connection_has_error(c))
        return -1;
    error=xcb_request_check(c,cookie);
    int rejected=error!=NULL;
    free(error);
    if (xcb_connection_has_error(c))
        return -1;
    f->phase=rejected ? N150_READY : N150_PRESENT;
    if (rejected)
        return -1;
    s->last_pts=pts;
    s->submitted++;
    return 0;
}

int
n150_video_screen(void *opaque, const VADRMPRIMESurfaceDescriptor *p, int64_t pts)
{
    struct n150_screen *s=opaque;
    if (!s || pts<0 || (s->submitted && pts<=s->last_pts) ||
        !n150_output_valid(p) || drain(s))
        return -1;
    struct n150_frame *f=s->frame;
    PFNEGLCREATEIMAGEKHRPROC create=(PFNEGLCREATEIMAGEKHRPROC)
        eglGetProcAddress("eglCreateImageKHR");
    if (!create)
        return -1;
    uint64_t mod=p->objects[0].drm_format_modifier;
    EGLint attrs[]={
        EGL_WIDTH,p->width,EGL_HEIGHT,p->height,
        EGL_LINUX_DRM_FOURCC_EXT,p->layers[0].drm_format,
        EGL_DMA_BUF_PLANE0_FD_EXT,p->objects[0].fd,
        EGL_DMA_BUF_PLANE0_OFFSET_EXT,p->layers[0].offset[0],
        EGL_DMA_BUF_PLANE0_PITCH_EXT,p->layers[0].pitch[0],
        EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT,(EGLint)mod,
        EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT,(EGLint)(mod>>32),EGL_NONE
    };
    s->input=create(f->display,EGL_NO_CONTEXT,EGL_LINUX_DMA_BUF_EXT,NULL,attrs);
    if (!s->input)
        return -1;
    /* vaSyncSurface2 has already waited for VPP. This fence orders local
     * GL commands only and cannot substitute for producer synchronization. */
    GLsync ready=glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);
    if (!ready)
        return -1;
    int rc=n150_draw_image(f,s->pass,s->input,ready,true,true);
    glDeleteSync(ready);
    if (rc || glGetError()!=GL_NO_ERROR)
        return -1;
    int64_t start=now_us();
    for (;;) {
        int result=n150_poll(f);
        if (result==N150_COMPLETE)
            break;
        if (result!=N150_PENDING || pause_until(start))
            return -1;
    }
    if (release_input(s) || pace(s,pts))
        return -1;
    return present_copy(s,pts);
}
