// SPDX-License-Identifier: MIT
// Linux-only adapter for the existing probe11.h client. No display or GLX.
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define REQUIRE assert
typedef unsigned char GLubyte, GLboolean;
typedef unsigned int GLenum;
typedef int GLint;
enum { GL_DRAW_BUFFER=0x0C01, GL_READ_BUFFER=0x0C02, GL_SCISSOR_TEST=0x0C11,
       GL_FRONT=0x0404, GL_BACK=0x0405, GL_DITHER=0x0BD0, GL_NO_ERROR=0,
       GL_COLOR_BUFFER_BIT=0x4000, GL_UNSIGNED_BYTE=0x1401, GL_RGBA=0x1908,
       GL_PACK_ALIGNMENT=0x0D05, GL_UNPACK_ALIGNMENT=0x0CF5 };
extern void glDrawBuffer(unsigned), glReadBuffer(unsigned);
extern void glClearColor(float,float,float,float), glClear(unsigned), glFinish(void);
extern void glDisable(unsigned), glEnable(unsigned), glPixelStorei(unsigned,int);
extern void glViewport(int,int,int,int), glRasterPos2f(float,float), glScissor(int,int,int,int);
extern void glDrawPixels(int,int,unsigned,unsigned,const void *);
extern void glReadPixels(int,int,int,int,unsigned,unsigned,void *);
extern void glGetIntegerv(unsigned,int *);
extern const GLubyte *glGetString(unsigned);
extern unsigned glGetError(void);
extern void *eglGetPlatformDisplay(unsigned,void *,const intptr_t *);
extern unsigned eglInitialize(void *,int *,int *), eglBindAPI(unsigned);
extern unsigned eglChooseConfig(void *,const int *,void **,int,int *);
extern void *eglCreateContext(void *,void *,void *,const int *);
extern void *eglCreatePbufferSurface(void *,void *,const int *);
extern unsigned eglMakeCurrent(void *,void *,void *,void *);
extern unsigned eglDestroyContext(void *,void *), eglDestroySurface(void *,void *);
extern unsigned eglTerminate(void *), eglReleaseThread(void);
#include "probe.inc"
static void session(int i) {
    int major,minor,n;
    void *cfg;
    void *d=eglGetPlatformDisplay(0x31DD, NULL, NULL); /* surfaceless */
    assert(d && eglInitialize(d,&major,&minor) && eglBindAPI(0x30A2)); /* OpenGL */
    const int attrs[]={0x3033,1,0x3040,8,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3038};
    const int dims[]={0x3057,32,0x3056,32,0x3038};
    assert(eglChooseConfig(d,attrs,&cfg,1,&n) && n==1);
    void *s=eglCreatePbufferSurface(d,cfg,dims);
    void *ctx=eglCreateContext(d,cfg,NULL,NULL);
    assert(s && ctx && eglMakeCurrent(d,s,s,ctx));
    const char *name=(const char *)glGetString(0x1F01);
    assert(name && strstr(name,"llvmpipe"));
    printf("Session %d, EGL %d.%d, renderer %s, OpenGL %s\n",i,major,minor,name,glGetString(0x1F02));
    glReadBuffer(GL_FRONT);
    glDrawBuffer(GL_FRONT);
    assert(glGetError()==GL_NO_ERROR);
    pixels11(0);
    assert(eglMakeCurrent(d,NULL,NULL,NULL) && eglMakeCurrent(d,s,s,ctx));
    glClearColor(0,1,1,1);
    glClear(GL_COLOR_BUFFER_BIT);
    GLubyte rgb[4]={0};
    glReadPixels(2,2,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgb);
    assert(glGetError()==GL_NO_ERROR && colour11(rgb)==0x00ffff);
    assert(eglMakeCurrent(d,NULL,NULL,NULL));
    assert(eglDestroySurface(d,s) && eglDestroyContext(d,ctx) && eglTerminate(d));
    assert(eglReleaseThread());
    puts("Pbuffer unbind, bind again, cyan readback and close PASS");
}
int main(void) {
    assert(getenv("LIBGL_ALWAYS_SOFTWARE") && !strcmp(getenv("LIBGL_ALWAYS_SOFTWARE"),"1"));
    assert(getenv("GALLIUM_DRIVER") && !strcmp(getenv("GALLIUM_DRIVER"),"llvmpipe"));
    assert(!getenv("DISPLAY") && !getenv("WAYLAND_DISPLAY"));
    session(1);
    session(2);
}
