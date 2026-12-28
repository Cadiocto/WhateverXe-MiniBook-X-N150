// SPDX-License-Identifier: MIT
/* Real GLES calls in an isolated llvmpipe context. Never connects to X. */
#include "rotate.h"
#include "hostgl.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern void *eglGetPlatformDisplay(unsigned,void *,const intptr_t *);
extern unsigned eglInitialize(void *,int *,int *),eglBindAPI(unsigned);
extern unsigned eglChooseConfig(void *,const int *,void **,int,int *);
extern void *eglCreateContext(void *,void *,void *,const int *);
extern unsigned eglMakeCurrent(void *,void *,void *,void *),eglDestroyContext(void *,void *);
extern unsigned eglTerminate(void *);
extern void glGenTextures(int,unsigned *),glDeleteTextures(int,const unsigned *);
extern void glTexStorage2D(unsigned,int,unsigned,int,int);
extern void glTexSubImage2D(unsigned,int,int,int,int,int,unsigned,unsigned,const void *);
extern void glReadPixels(int,int,int,int,unsigned,unsigned,void *);
extern const unsigned char *glGetString(unsigned);
extern void glGetIntegerv(unsigned,int *);
extern void glGenRenderbuffers(int,unsigned *),glDeleteRenderbuffers(int,const unsigned *);
extern void glRenderbufferStorage(unsigned,unsigned,int,int);
extern void glRenderbufferStorageMultisample(unsigned,int,unsigned,int,int);
extern void glFramebufferRenderbuffer(unsigned,unsigned,unsigned,unsigned);
extern void glBindRenderbuffer(unsigned,unsigned);
enum { RB=0x8D41, RBB=0x8CA7, DB=0x8CA6, RGB565=0x8D62, W=1920, H=1200 };
#ifndef PRIOR
static uint32_t src[W*H], dst[H*W], video[320*192];
#endif

static void storage(unsigned fb, unsigned rb, int w, int h, unsigned fmt, unsigned samples)
{
    glBindRenderbuffer(RB,rb);
    if (samples)
        glRenderbufferStorageMultisample(RB,samples,fmt,w,h);
    else
        glRenderbufferStorage(RB,fmt,w,h);
    glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,RB,rb);
    assert(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    assert(glGetError()==GL_NO_ERROR);
}

static void invalid(struct n150_rotate *pass, unsigned tex, unsigned fb, unsigned rb)
{
    const struct n150_box full = {0,0,W,H};
    const int layout[][4] = {
        {H-1,W,GL_RGBA8,0}, {H,W-1,GL_RGBA8,0}, {W,H,GL_RGBA8,0},
        {H,W,RGB565,0}, {H,W,GL_RGBA8,4}
    };
    for (unsigned i=0;i<sizeof(layout)/sizeof(layout[0]);i++) {
        const int *s=layout[i];
        storage(fb,rb,H,W,GL_RGBA8,0);
        /* Same names after storage replacement, still complete. */
        storage(fb,rb,s[0],s[1],s[2],s[3]);
        glBindRenderbuffer(RB,0);
        glBindFramebuffer(GL_FRAMEBUFFER,0);
        int rc=n150_rotate_damage(pass,tex,fb,true,true,&full,1);
#ifdef PRIOR
        assert(!rc);
#else
        assert(rc<0);
#endif
        int bound=-1;
        glGetIntegerv(RBB,&bound);
        assert(bound==0);
        glGetIntegerv(DB,&bound);
        assert(bound==0 && !glGetError());
    }
#ifdef PRIOR
    puts("PRIOR 5/5 complete but incompatible framebuffers accepted");
#else
    puts("FIXED 5/5 incompatible framebuffers rejected before draw");
#endif
}

#ifndef PRIOR
static void movie(struct n150_rotate *pass, unsigned tex, unsigned fb, unsigned rb,
    int top, int otop, const char *path)
{
    FILE *f=fopen(path,"rb");
    assert(f);
    storage(fb,rb,H,W,otop ? GL_RGBA8 : 0x8051,0);
    glBindFramebuffer(GL_FRAMEBUFFER,0);
    const struct n150_box full={0,0,W,H};
    const struct n150_box active={0,24,W,H-48};
    for (unsigned frame=0;frame<12;frame++) {
        assert(fread(video,1,sizeof video,f)==sizeof video);
        for (int y=0;y<H;y++) {
            for (int x=0;x<W;x++) {
                /* After frame zero, poison the source bars. Damage must
                 * not overwrite the retained 24-pixel destination edges. */
                uint32_t color = y<24 || y>=H-24 ?
                    (frame ? 0xffaa55ccu : 0xff000000u | (uint32_t)(W*y+x)) :
                    video[((y-24)/6)*320+x/6];
                src[W*(top ? y : H-y-1)+x] = color;
            }
        }
        glBindTexture(GL_TEXTURE_2D,tex);
        glTexSubImage2D(GL_TEXTURE_2D,0,0,0,W,H,0x1908,0x1401,src);
        assert(!n150_rotate_damage(pass,tex,fb,top,otop,frame ? &active : &full,1));
        glBindFramebuffer(GL_FRAMEBUFFER,fb);
        glReadPixels(0,0,H,W,0x1908,0x1401,dst);
        glBindFramebuffer(GL_FRAMEBUFFER,0);
        assert(!glGetError());
        for (int row=0;row<W;row++) {
            for (int col=0;col<H;col++) {
                int x=otop ? row : W-1-row, y=H-1-col;
                uint32_t expected=(y<24 || y>=1176) ?
                    (0xff000000u | (uint32_t)(W*y+x)) :
                    video[(191-(col-24)/6)*320+x/6];
                if (dst[row*H+col]!=expected) {
                    fprintf(stderr,"mismatch at %u,%d,%d\n",frame,row,col);
                    exit(3);
                }
            }
        }
    }
    assert(fgetc(f)==EOF && !ferror(f));
    assert(!fclose(f));
    printf("top=%d target_top=%d 12 frames, %d exact pixels including retained bars\n",
        top,otop,W*H*12);
}
#endif

int main(int argc, char **argv)
{
    assert(getenv("LIBGL_ALWAYS_SOFTWARE") && !strcmp(getenv("LIBGL_ALWAYS_SOFTWARE"),"1"));
    assert(getenv("GALLIUM_DRIVER") && !strcmp(getenv("GALLIUM_DRIVER"),"llvmpipe"));
    void *d=eglGetPlatformDisplay(0x31DD,NULL,NULL);
    int major,minor,count;
    assert(d && eglInitialize(d,&major,&minor) && eglBindAPI(0x30a0));
    const int attrs[]={0x3033,1,0x3040,0x40,0x3038};
    const int version[]={0x3098,3,0x30fb,1,0x3038};
    void *cfg;
    assert(eglChooseConfig(d,attrs,&cfg,1,&count) && count==1);
    void *ctx=eglCreateContext(d,cfg,NULL,version);
    assert(ctx && eglMakeCurrent(d,NULL,NULL,ctx));
    const char *renderer=(const char *)glGetString(0x1f01);
    assert(renderer && strstr(renderer,"llvmpipe"));
    unsigned tex,fb,rb;
    glGenTextures(1,&tex);
    glBindTexture(GL_TEXTURE_2D,tex);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&fb);
    glGenRenderbuffers(1,&rb);
    struct n150_rotate pass={0};
    assert(!n150_rotate_init(&pass));
    invalid(&pass,tex,fb,rb);
#ifdef PRIOR
    (void)argv;
    assert(argc==1);
#else
    assert(argc==5);
    for (int i=0;i<4;i++)
        movie(&pass,tex,fb,rb,i/2,i%2,argv[i+1]);
#endif
    n150_rotate_fini(&pass);
    glDeleteFramebuffers(1,&fb);
    glDeleteRenderbuffers(1,&rb);
    glDeleteTextures(1,&tex);
    assert(!glGetError());
    assert(eglMakeCurrent(d,NULL,NULL,NULL));
    assert(eglDestroyContext(d,ctx) && eglTerminate(d));
    return 0;
}
