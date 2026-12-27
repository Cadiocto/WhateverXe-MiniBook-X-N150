// SPDX-License-Identifier: MIT
// Inject GL state changes in the llvmpipe control only. No driver events.
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "first.h"
#if !defined(CHECK3_SOFTWARE) || defined(CHECK3_QUALIFICATION) || defined(NDEBUG)
#error Requires isolated software control
#endif

enum { SSBO=0x90d2, COPY_WRITE=0x8f37 };
extern void __real_glBindBufferRange(unsigned,unsigned,unsigned,intptr_t,intptr_t);
extern void __real_glDispatchCompute(unsigned,unsigned,unsigned);
extern void *__real_glMapBufferRange(unsigned,intptr_t,intptr_t,unsigned);
extern unsigned __real_glClientWaitSync(void *,unsigned,uint64_t);
extern void glGenBuffers(int,unsigned *), glBindBuffer(unsigned,unsigned);
extern void glBufferData(unsigned,intptr_t,const void *,unsigned);
extern void glCopyBufferSubData(unsigned,unsigned,intptr_t,intptr_t,intptr_t);
extern unsigned glGetError(void);
static unsigned dispatch, maps, changed;

void __wrap_glBindBufferRange(unsigned target, unsigned index, unsigned name,
    intptr_t start, intptr_t length)
{
    if (name && getenv("WIDE")) {
        assert(start==4096 && length==4096 && target==SSBO && !index);
        changed++;
        length=8192;
    }
    __real_glBindBufferRange(target,index,name,start,length);
}
void __wrap_glDispatchCompute(unsigned x,unsigned y,unsigned z)
{
    ++dispatch;
    __real_glDispatchCompute(x,y,z);
}
void *__wrap_glMapBufferRange(unsigned target,intptr_t off,intptr_t size,unsigned access)
{
    ++maps;
    return __real_glMapBufferRange(target,off,size,access);
}
unsigned __wrap_glClientWaitSync(void *f,unsigned flags,uint64_t ns)
{
    unsigned state=__real_glClientWaitSync(f,flags,ns);
    if (getenv("COPY")) {
        unsigned other;
        assert(state==0x911a || state==0x911c);
        glGenBuffers(1,&other);
        glBindBuffer(COPY_WRITE,other);
        glBufferData(COPY_WRITE,12288,NULL,0x88e9);
        glCopyBufferSubData(SSBO,COPY_WRITE,0,0,12288);
        glBindBuffer(SSBO,other);
        assert(other && !glGetError());
        ++changed;
    }
    return state;
}
void check_drift(int rc,const struct first_result *r)
{
    int wide=getenv("WIDE")!=NULL;
    assert(changed==1 && r->control && !r->executor && !r->stopped && !r->cleanup);
    printf("CPU correctness elapsed_ns=%llu budget_ns=30000000000\n", (unsigned long long)r->ns);
    printf("%s rc=%d dispatch=%u readbacks=%u exact=%d\n",
        wide ? "oversized range" : "copied buffer", rc,dispatch,maps,r->exact);
#ifdef BEFORE
    assert(rc==FIRST_CONTROL && dispatch==1 && maps==1 && r->exact);
#else
    assert(rc==(wide ? FIRST_ARM : FIRST_PROVENANCE));
    assert(dispatch==!wide && maps==0 && !r->exact && r->sent==!wide);
#endif
}
