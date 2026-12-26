/* SPDX-License-Identifier: MIT */
#include "bo.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "encoders.h"

static struct bo_snapshot image;

static void
fixture(struct bo_path *path,struct bo_observation *obs,unsigned len,unsigned n)
{
    struct bo_path p={.domain=77,.epoch=13,.va=0x456789abc000,.root_dma=4096,
        .limit=1ULL<<46,.object=7,.context=42,.seqno=88,.word=55,
        .protected_pa=0x200000,.protected_end=0x2200000,.pat=n%4,
        .expected=0x1234,.has_scratch=1};
    struct bo_observation o={.domain=77,.epoch=13,.object=7,.context=42,.seqno=88,
        .time_ns=1,.interrupt_counter=999,.completed_irq_seqno=87,
        .cpu_sync_generation=3,.image=&image};
    memset(&image,0,sizeof(image));
    for (unsigned i=0;i<5;i++)
        p.pages[i]=(struct proof_page){4096*(i+1),(1ULL<<40)+4096*i,13,77,4096};
    for (unsigned i=0;i<4;i++) {
        unsigned level=3-i;
        uint64_t d=0x10000*(level+1);
        p.scratch[level]=(struct proof_page){d,(1ULL<<41)+d,13,77,level?4096:len};
        uint64_t fill=level?gen8_pde_encode(d,I915_CACHE_NONE):gen12_pte_encode(d,3,0);
        for (unsigned j=0;j<512;j++) {
            image.table[i][j]=fill;
            if (i) image.filler[level][j]=fill;
        }
        unsigned ix=(p.va>>(39-9*i))&511;
        image.table[i][ix]=i==3?gen12_pte_encode(p.pages[4].dma,p.pat,0):
            gen8_pde_encode(p.pages[i+1].dma,I915_CACHE_LLC);
    }
    *path=p;
    *obs=o;
}

#ifndef WITH_CHAIN
static void
test(unsigned len, unsigned n)
{
    struct bo_check c={0};
    struct bo_path p;
    struct bo_observation o;
    fixture(&p,&o,len,n);
    switch(n) {
    case 1:p.has_scratch=0;break;
    case 2:p.scratch[1].epoch--;break;
    case 3:p.scratch[2].domain++;break;
    case 4:p.scratch[0].cpu=p.protected_pa-len+4096;break;
    case 5:p.scratch[0].cpu=p.pages[0].cpu-len+4096;break;
    case 6:p.scratch[0].length=8192;break;
    case 7:p.scratch[2].cpu=p.scratch[0].cpu+len-4096;break;
    case 8:p.scratch[0].cpu=p.limit-len+4096;break;
    case 9:image.table[2][511]^=16;break;
    case 10:image.table[3][0]^=2;break;
    case 11:image.filler[0][511]=0;break;
    case 12:image.filler[1][70]=image.filler[2][70];break;
    case 13:image.filler[2][0]^=4096;break;
    case 14:image.bytes[len-1]=1;break;
    case 15:o.image=NULL;break;
    case 16:p.scratch[0].dma+=2048;break;
    case 17:p.scratch[3].dma=p.scratch[0].dma+len-4096;break;
    }
    int rc=bo_open(&c,&p,&o,100);
    if (n>=1 && n<=17) {assert(rc && !bo_retained(&c));return;}
    assert(!rc && bo_retained(&c) && !c.before.image);
    o.time_ns++;o.cpu_sync_generation++;
    if (n==18)image.bytes[0]=1;
    if (n==19)image.table[0][0]^=8;
    rc=bo_observe(&c,CONTROL,&o);
    if (n==18 || n==19) {assert(rc && bo_retained(&c));return;}
    assert(!rc && !c.before.image);
    o.time_ns++;o.cpu_sync_generation++;
    o.fence_status=1;o.completed_irq_seqno=p.seqno;o.interrupt_counter++;
    o.page[p.word]=p.expected;
    if (n==20)image.filler[1][511]^=1;
    if (n==21)image.bytes[len-1]=2;
    if (n==22)image.table[3][(p.va>>12)&511]^=4096;
    if (n==23)o.image=NULL;
    rc=bo_observe(&c,RESULT,&o);
    assert((!rc)==(n==0) && bo_retained(&c) && bo_observe(&c,RESULT,&o));
}

int main(void)
{
    for (unsigned n=0;n<24;n++) {
        test(4096,n);
        test(65536,n);
    }
    puts("PASS 48 private scratch cases, 4K/64K, seven tables at three observations, no device access");
}
#endif
