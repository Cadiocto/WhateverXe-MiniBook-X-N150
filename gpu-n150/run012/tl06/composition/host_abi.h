// SPDX-License-Identifier: MIT
// Linux amd64 compile adapter for hosts without development headers.
// Normal builds include vendor headers from EGL, GLES3, GBM and libxcb.
typedef void *EGLDisplay, *EGLContext, *EGLImageKHR, *GLsync;
typedef int EGLint;
typedef EGLImageKHR (*PFNEGLCREATEIMAGEKHRPROC)(EGLDisplay,EGLContext,unsigned,void *,const EGLint *);
typedef unsigned (*PFNEGLDESTROYIMAGEKHRPROC)(EGLDisplay,EGLImageKHR);
typedef void (*PFNGLEGLIMAGETARGETRENDERBUFFERSTORAGEOESPROC)(unsigned,void *);
typedef struct xcb_connection_t xcb_connection_t;
typedef struct { unsigned sequence; } xcb_void_cookie_t;
typedef struct xcb_generic_error_t xcb_generic_error_t;
struct gbm_bo;
#define EGL_EXTENSIONS 0x3055
#define EGL_NO_CONTEXT ((void *)0)
#define EGL_WIDTH 0x3057
#define EGL_HEIGHT 0x3056
#define EGL_LINUX_DMA_BUF_EXT 0x3270
#define EGL_LINUX_DRM_FOURCC_EXT 0x3271
#define EGL_DMA_BUF_PLANE0_FD_EXT 0x3272
#define EGL_DMA_BUF_PLANE0_OFFSET_EXT 0x3273
#define EGL_DMA_BUF_PLANE0_PITCH_EXT 0x3274
#define EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT 0x3443
#define EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT 0x3444
#define EGL_NONE 0x3038
#define GL_RENDERBUFFER 0x8D41
#define GL_RENDERBUFFER_WIDTH 0x8D42
#define GL_RENDERBUFFER_HEIGHT 0x8D43
#define GL_READ_FRAMEBUFFER 0x8CA8
#define GL_DRAW_FRAMEBUFFER 0x8CA9
#define GL_COLOR_BUFFER_BIT 0x4000
#define GL_NEAREST 0x2600
#define GL_SYNC_GPU_COMMANDS_COMPLETE 0x9117
#define GL_TIMEOUT_EXPIRED 0x911B
#define GL_CONDITION_SATISFIED 0x911C
#define GL_ALREADY_SIGNALED 0x911A
#define GL_EXTENSIONS 0x1F03
#define GBM_FORMAT_XRGB8888 0x34325258U
extern void (*eglGetProcAddress(const char *))(void);
extern EGLDisplay eglGetCurrentDisplay(void);
extern EGLContext eglGetCurrentContext(void);
extern const char *eglQueryString(EGLDisplay,int);
extern void glGenRenderbuffers(int,unsigned *),glDeleteRenderbuffers(int,const unsigned *);
extern void glBindRenderbuffer(unsigned,unsigned),glGetRenderbufferParameteriv(unsigned,unsigned,int *);
extern void glFramebufferRenderbuffer(unsigned,unsigned,unsigned,unsigned);
extern void glGenTextures(int,unsigned *),glDeleteTextures(int,const unsigned *);
extern void glTexStorage2D(unsigned,int,unsigned,int,int);
extern void glBlitFramebuffer(int,int,int,int,int,int,int,int,unsigned,unsigned);
extern GLsync glFenceSync(unsigned,unsigned);
extern unsigned glClientWaitSync(GLsync,unsigned,uint64_t);
extern void glFlush(void),glDeleteSync(GLsync);
extern const unsigned char *glGetString(unsigned);
extern uint32_t gbm_bo_get_width(struct gbm_bo *),gbm_bo_get_height(struct gbm_bo *);
extern uint32_t gbm_bo_get_format(struct gbm_bo *),gbm_bo_get_stride(struct gbm_bo *);
extern int gbm_bo_get_plane_count(struct gbm_bo *),gbm_bo_get_fd(struct gbm_bo *);
extern uint32_t gbm_bo_get_offset(struct gbm_bo *,int);
extern uint64_t gbm_bo_get_modifier(struct gbm_bo *);
extern int xcb_connection_has_error(xcb_connection_t *);
extern uint32_t xcb_generate_id(xcb_connection_t *);
extern xcb_generic_error_t *xcb_request_check(xcb_connection_t *,xcb_void_cookie_t);
extern xcb_void_cookie_t xcb_free_pixmap_checked(xcb_connection_t *,uint32_t);
extern xcb_void_cookie_t xcb_dri3_pixmap_from_buffer_checked(xcb_connection_t *,uint32_t,uint32_t,
    uint32_t,uint16_t,uint16_t,uint16_t,uint8_t,uint8_t,int32_t);
extern xcb_void_cookie_t xcb_present_pixmap_checked(xcb_connection_t *,uint32_t,uint32_t,uint32_t,
    uint32_t,uint32_t,int16_t,int16_t,uint32_t,uint32_t,uint32_t,uint32_t,uint64_t,uint64_t,
    uint64_t,uint32_t,const void *);
#define GL_TIMEOUT_IGNORED UINT64_MAX
extern unsigned char glIsSync(GLsync);
extern void glWaitSync(GLsync,unsigned,uint64_t);
#define XCB_PRESENT_EVENT_MASK_IDLE_NOTIFY 4
typedef struct { unsigned sequence; } xcb_get_geometry_cookie_t;
typedef struct { uint8_t response_type,depth; uint16_t sequence; uint32_t length,root;
    int16_t x,y; uint16_t width,height,border_width; uint8_t pad0[2]; } xcb_get_geometry_reply_t;
extern xcb_get_geometry_cookie_t xcb_get_geometry(xcb_connection_t *,uint32_t);
extern xcb_get_geometry_reply_t *xcb_get_geometry_reply(xcb_connection_t *,
    xcb_get_geometry_cookie_t,xcb_generic_error_t **);
extern xcb_void_cookie_t xcb_present_select_input_checked(xcb_connection_t *,
    uint32_t,uint32_t,uint32_t);
typedef struct {
	uint8_t response_type, extension;
	uint16_t sequence;
	uint32_t length;
	uint16_t event_type;
	uint8_t pad0[2];
	uint32_t event, window, serial, pixmap, idle_fence, full_sequence;
} xcb_present_idle_notify_event_t;
