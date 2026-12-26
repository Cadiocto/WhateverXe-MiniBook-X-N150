// SPDX-License-Identifier: MIT
// One SSBO, one bounded public GLES operation. The host runner only accepts
// llvmpipe. No raw DRM submit, device node, MMIO, kernel entry or modeset.
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include "hostgl.h"
extern void glGenBuffers(int,unsigned *),glDeleteBuffers(int,const unsigned *);
extern void glBindBuffer(unsigned,unsigned),glBindBufferRange(unsigned,unsigned,unsigned,intptr_t,intptr_t);
extern void glBufferData(unsigned,intptr_t,const void *,unsigned);
extern void glDispatchCompute(unsigned,unsigned,unsigned),glMemoryBarrier(unsigned);
extern void *glFenceSync(unsigned,unsigned);
extern void glDeleteSync(void *);
extern unsigned glClientWaitSync(void *,unsigned,uint64_t);
extern void *glMapBufferRange(unsigned,intptr_t,intptr_t,unsigned);
extern unsigned char glUnmapBuffer(unsigned);
enum {SSBO=0x90d2, BLOCK=1024, SIZE=BLOCK*3, TARGET=BLOCK+511};
static int guarded_compute(void)
{
    static const char *src =
        "#version 310 es\n"
        "layout(local_size_x=1) in;\n"
        "layout(std430,binding=0) buffer Sample { uint data[1024]; };\n"
        "void main(){data[511] ^= 0x9e3779b9u;}\n";
    uint32_t expected[SIZE];
    unsigned shader=glCreateShader(0x91b9), prog=glCreateProgram(), b=0;
    int ok=0;
    if (!shader || !prog) return -1;
    glShaderSource(shader,1,&src,NULL);
    glCompileShader(shader);
    glGetShaderiv(shader,GL_COMPILE_STATUS,&ok);
    if (!ok) return -2;
    glAttachShader(prog,shader);
    glLinkProgram(prog);
    glGetProgramiv(prog,GL_LINK_STATUS,&ok);
    if (!ok) return -3;
    glDeleteShader(shader);
    for (unsigned j=0;j<SIZE;j++)
        expected[j]=0xc93f7801u^(j*0x3c6ef35fu);
    glGenBuffers(1,&b);
    glBindBuffer(SSBO,b);
    glBufferData(SSBO,sizeof expected,expected,0x88e9);
    glBindBufferRange(SSBO,0,b,4096,4096);
    glUseProgram(prog);
    if (!b || glGetError()!=0) return -4;
    struct timespec start,now;
    if (clock_gettime(CLOCK_MONOTONIC,&start)) return -5;
    glDispatchCompute(1,1,1);
    glMemoryBarrier(0x200); // GL_BUFFER_UPDATE_BARRIER_BIT, CPU map next
    void *sync=glFenceSync(0x9117,0);
    if (!sync || glGetError()!=0) return -6;
    unsigned state=glClientWaitSync(sync,1,100000000);
    if (clock_gettime(CLOCK_MONOTONIC,&now)) return -7;
    int64_t ns=(now.tv_sec-start.tv_sec)*INT64_C(1000000000)+now.tv_nsec-start.tv_nsec;
    if ((state!=0x911a && state!=0x911c) || ns<0 || ns>=100000000 ||
        glGetError()!=0) return -8;
    expected[TARGET]^=0x9e3779b9u;
    const uint32_t *p=glMapBufferRange(SSBO,0,sizeof expected,1);
    if (!p || glGetError()!=0) return -9;
    int changed=memcmp(p,expected,sizeof expected);
    if (!glUnmapBuffer(SSBO) || changed || glGetError()!=0) return -10;
    glDeleteSync(sync);
    glBindBufferRange(SSBO,0,0,0,0);
    glBindBuffer(SSBO,0);
    glUseProgram(0);
    glDeleteBuffers(1,&b);
    glDeleteProgram(prog);
    if (glGetError()!=0) return -11;
    printf("one SSBO, center word + 3071 invariant words, signal after %lld ns PASS\n",
           (long long)ns);
    return 0;
}
