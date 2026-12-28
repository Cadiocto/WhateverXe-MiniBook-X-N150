/* SPDX-License-Identifier: MIT
 * Linux CPU fixture for TL11 n150_bind. EGL and GBM below are test doubles.
 * Real libxcb transfers a memfd to a local protocol peer. No render node,
 * X server, physical display or public transport is used.
 */
#define _GNU_SOURCE
#include "composition.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

enum { ACCEPT, REJECT, LOST };
static int display, context, image, serial, drops, imports, last;
static uint32_t stride = 4800;
static uint64_t modifier;
static int plane_count = 1;
struct gbm_bo { int fd; };
static struct gbm_bo storage;
#define OWN(b) assert((b) == &storage)
uint32_t gbm_bo_get_width(struct gbm_bo *b) { OWN(b); return 1200; }
uint32_t gbm_bo_get_height(struct gbm_bo *b) { OWN(b); return 1920; }
uint32_t gbm_bo_get_format(struct gbm_bo *b) { OWN(b); return GBM_FORMAT_XRGB8888; }
int gbm_bo_get_plane_count(struct gbm_bo *b) { OWN(b); return plane_count; }
uint32_t gbm_bo_get_offset(struct gbm_bo *b, int i) { OWN(b); assert(!i); return 0; }
uint64_t gbm_bo_get_modifier(struct gbm_bo *b) { OWN(b); return modifier; }
uint32_t gbm_bo_get_stride(struct gbm_bo *b) { OWN(b); return stride; }
int gbm_bo_get_fd(struct gbm_bo *b)
{
    OWN(b);
    if (serial++) assert(fcntl(last, F_GETFD) < 0 && errno == EBADF);
    last = dup(b->fd);
    assert(last >= 0);
    return last;
}
EGLDisplay eglGetCurrentDisplay(void) { return &display; }
EGLContext eglGetCurrentContext(void) { return &context; }
const char *eglQueryString(EGLDisplay d, EGLint name)
{
    assert(d == &display && name == EGL_EXTENSIONS);
    return "EGL_KHR_image_base EGL_EXT_image_dma_buf_import EGL_EXT_image_dma_buf_import_modifiers";
}
const GLubyte *glGetString(GLenum name)
{
    assert(name == GL_EXTENSIONS);
    return (const GLubyte *)"GL_OES_EGL_image";
}
static EGLImageKHR create(EGLDisplay d, EGLContext c, EGLenum target,
    EGLClientBuffer buf, const EGLint *attrs)
{
    const EGLint expected[] = {
        EGL_WIDTH,1200,EGL_HEIGHT,1920,EGL_LINUX_DRM_FOURCC_EXT,GBM_FORMAT_XRGB8888,
        EGL_DMA_BUF_PLANE0_FD_EXT,last,EGL_DMA_BUF_PLANE0_OFFSET_EXT,0,
        EGL_DMA_BUF_PLANE0_PITCH_EXT,4800,EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT,0,
        EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT,0,EGL_NONE
    };
    assert(d == &display && !c && target == EGL_LINUX_DMA_BUF_EXT && !buf);
    assert(!memcmp(attrs,expected,sizeof(expected)) && fcntl(last,F_GETFD) >= 0);
    ++imports;
    return &image;
}
static EGLBoolean destroy(EGLDisplay d, EGLImageKHR i)
{
    assert(d == &display && i == &image && !drops++);
    return EGL_TRUE;
}
__eglMustCastToProperFunctionPointerType eglGetProcAddress(const char *name)
{
    if (!strcmp(name,"eglCreateImageKHR"))
        return (__eglMustCastToProperFunctionPointerType)create;
    assert(!strcmp(name,"eglDestroyImageKHR"));
    return (__eglMustCastToProperFunctionPointerType)destroy;
}
int n150_gl_init(struct n150_frame *f, EGLImageKHR i)
{
    assert(i == &image && f->bo == &storage);
    return 0;
}
int n150_gl_fini(struct n150_frame *f)
{
    assert(!f->pixmap && !f->selector && f->image == &image);
    return 0;
}

static void peer(int fd, int mode)
{
    unsigned char buf[64];
    assert(recv(fd, buf, 12, MSG_WAITALL) == 12 && buf[0] == 'l');
    const unsigned char setup[40] = {
        [0]=1,[2]=11,[6]=8,[15]=1,[16]=255,[17]=255,
        [26]=255,[27]=255,[32]=32,[33]=32,[34]=8,[35]=255
    };
    assert(write(fd,setup,40) == 40);
    uint32_t eid=0, pix=0;
    int imported=0, done=0;
    for (unsigned seq=1; seq<20; seq++) {
        struct iovec vec = {buf,4};
        union { struct cmsghdr align; char data[CMSG_SPACE(sizeof(int))]; } control;
        struct msghdr msg = { .msg_iov=&vec, .msg_iovlen=1,
            .msg_control=control.data, .msg_controllen=sizeof(control.data) };
        assert(recvmsg(fd,&msg,MSG_WAITALL) == 4 && !(msg.msg_flags & MSG_CTRUNC));
        size_t len=4u*(buf[2] + 256u*buf[3]);
        assert(len>=4 && len<=sizeof(buf));
        if (len>4) assert(recv(fd,buf+4,len-4,MSG_WAITALL)==(ssize_t)len-4);
        struct cmsghdr *cm=CMSG_FIRSTHDR(&msg);
        assert((cm!=NULL)==(buf[0]==129));
        uint8_t rep[32]={1,0,seq};
        if (buf[0]==98) {
            assert((len==16 && !memcmp(buf+8,"Present",7)) ||
                (len==12 && !memcmp(buf+8,"DRI3",4)));
            rep[8]=1;
            rep[9]=len==16 ? 128 : 129;
        } else if (buf[0]==14) {
            assert(len==8 && buf[4]==21);
            rep[1]=24;
            rep[16]=0xb0; rep[17]=4;
            rep[18]=0x80; rep[19]=7;
        } else if (buf[0]==128) {
            xcb_present_select_input_request_t sel;
            assert(len==sizeof(sel) && buf[1]==XCB_PRESENT_SELECT_INPUT);
            memcpy(&sel,buf,len);
            assert(sel.window==21 && sel.eid);
            if (!eid) {
                eid=sel.eid;
                assert(sel.event_mask==XCB_PRESENT_EVENT_MASK_IDLE_NOTIFY);
            } else {
                assert(sel.eid==eid && !sel.event_mask && !pix && imported==1);
                done=1;
            }
            continue;
        } else if (buf[0]==129) {
            xcb_dri3_pixmap_from_buffer_request_t r;
            assert(eid && !imported++ && len==sizeof(r));
            memcpy(&r,buf,len);
            assert(r.minor_opcode==XCB_DRI3_PIXMAP_FROM_BUFFER && r.drawable==21);
            assert(r.width==1200 && r.height==1920 && r.size==4800*1920 &&
                r.depth==24 && r.bpp==32 && r.stride==4800 && r.pixmap && r.pixmap!=eid);
            assert(cm->cmsg_type==SCM_RIGHTS && cm->cmsg_level==SOL_SOCKET &&
                cm->cmsg_len==CMSG_LEN(sizeof(int)));
            int got;
            struct stat a,b;
            memcpy(&got,CMSG_DATA(cm),sizeof(got));
            assert(!fstat(got,&a) && !fstat(storage.fd,&b) && got!=storage.fd);
            assert(a.st_dev==b.st_dev && a.st_ino==b.st_ino && a.st_size==r.size);
            assert(!close(got));
            if (mode==LOST) return;
            if (mode==ACCEPT) { pix=r.pixmap; continue; }
            rep[0]=0; rep[1]=8; rep[8]=2; rep[10]=129; /* BadMatch */
        } else if (buf[0]==54) {
            uint32_t id;
            memcpy(&id,buf+4,sizeof(id));
            assert(mode==ACCEPT && pix && pix==id);
            pix=0;
            continue;
        } else assert(buf[0]==43 && len==4); /* GetInputFocus barrier */
        assert(write(fd,rep,sizeof(rep))==sizeof(rep));
        if (done) {
            assert(!recv(fd,buf,1,0));
            return;
        }
    }
    abort();
}
static void run(int mode)
{
    int pair[2], status;
    serial=imports=drops=0;
    assert(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));
    pid_t pid=fork();
    assert(pid>=0);
    if (!pid) {
        close(pair[0]);
        alarm(5);
        peer(pair[1],mode);
        close(pair[1]);
        _exit(0);
    }
    close(pair[1]);
    xcb_connection_t *c=xcb_connect_to_fd(pair[0],NULL);
    assert(c && !xcb_connection_has_error(c));
    struct n150_frame f={0};
    modifier=1;
    assert(n150_bind(&f,&storage,&display,c,21)<0);
    modifier=0; plane_count=2;
    assert(n150_bind(&f,&storage,&display,c,21)<0);
    plane_count=1; stride=65536;
    assert(n150_bind(&f,&storage,&display,c,21)<0);
    stride=4800;
    assert(!serial && !imports && !f.connection && !f.bo);
    int rc=n150_bind(&f,&storage,&display,c,21);
    assert(serial==2 && imports==1 && fcntl(last,F_GETFD)<0 && errno==EBADF);
    if (mode==ACCEPT) {
        assert(!rc && f.selector && f.pixmap && !drops && f.phase==N150_FREE);
        assert(!n150_unbind(&f));
    } else assert(rc<0);
    if (mode==LOST)
        assert(f.phase==N150_HOLD && f.bo==&storage && f.pixmap && !drops && n150_unbind(&f));
    else assert(f.phase==N150_FREE && !f.bo && !f.connection && drops==1);
    xcb_disconnect(c);
    assert(waitpid(pid,&status,0)==pid && WIFEXITED(status) && !WEXITSTATUS(status));
}
int main(void)
{
    storage.fd=memfd_create("tl12",MFD_CLOEXEC);
    assert(storage.fd>=0 && !ftruncate(storage.fd,4800*1920));
    run(ACCEPT); run(REJECT); run(LOST);
    assert(!close(storage.fd));
    puts("DRI3 libxcb local peer: 3 SCM_RIGHTS, linear XRGB8888 1200x1920, selector, cleanup, BadMatch, HOLD. EGL/GBM simulated.");
}
