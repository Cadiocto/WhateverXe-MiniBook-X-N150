#include "scanout.h"
#include "adln-npe-properties.h"
#include <assert.h>
#include <stdio.h>
#define N(a) (sizeof(a)/sizeof((a)[0]))
static unsigned held, reads, ggc, fault;
static uint64_t epoch;
static int take(void *c,enum adln_fb_hold_kind h) {
    assert(h==held);
    if(fault==1u+h)return -17;
    held++;
    return 0;
}
static void drop(void *c,enum adln_fb_hold_kind h) { assert(h==--held); }
static int read16(void *c,uint16_t r,uint16_t *v) {
    assert(!held && r==ADLN_CFG_GGC);
    *v=(fault==7 && ggc)?0x200:0x100;
    ggc++;return 0;
}
static int read32(void *c,uint16_t r,uint32_t *v) {
    assert(!held && (r==ADLN_CFG_BSM_DW0 || r==ADLN_CFG_BSM_DW1));
    *v=r==ADLN_CFG_BSM_DW1?0:0xc0000000;
    return 0;
}
static int valid(void *c,uint64_t d,uint64_t e) {return d!=2 || e!=epoch;}
static int resolve(void *c,uint64_t d,uint64_t e,uint64_t dma,uint64_t *pa) {
    assert(held==6 && !valid(c,d,e));
    *pa=dma+0xb0000000+(fault==12?4096:0);
    return fault==13;
}
static int saved(void *c,uint64_t offset,uint64_t *out) {
    assert(held==6 && offset==0x100000+4096*reads);
    *out=0x10000001+4096*reads++;
    if(reads==2250) switch(fault) {
    case 8:*out=0;break;
    case 9:*out|=2;break;
    case 10:*out|=1ULL<<50;break;
    case 11:*out|=1ULL<<39;break;
    case 14:epoch++;break;
    case 15:return -1;
    }
    return 0;
}
static struct scan_input sample(void) {
    return (struct scan_input){
            .npe={{0,2,0},0x8086,0x46d4,0x030000,1,
                capture_regs,capture_assigned,capture_ranges,
                N(capture_regs),N(capture_assigned),N(capture_ranges),1ULL<<46},
            .pa_bits=46,.highest_pfn=(1ULL<<34)-1,
            .subsystem_vendor=0x1e50,.subsystem_device=0x8039,.primary=1,
            .width=1200,.height=1920,.pitch=4800,.bpp=32,
            .aperture_pa=((uint64_t)capture_assigned[6]<<32)+0x100000,
            .framebuffer_pa=0xc0000000,.domain=2,.epoch=5,
            .saved_config={NULL,read16,read32},.hold={take,drop},
            .resolve=resolve,.valid=valid};
}

#ifndef WITH_CHAIN
int main(void) {
    for(fault=0;fault<23;fault++) {
        struct scan_input in=sample();
        struct scan_plan s=SCAN_PLAN_INIT;
        epoch=5;reads=ggc=0;
        switch(fault) {
        case 16:in.npe.direct_native_npe=0;break;
        case 17:in.highest_pfn--;break;
        case 18:in.pitch--;break;
        case 19:in.framebuffer_pa+=0x1f00000;break;
        case 20:in.domain=4;break;
        case 21:in.aperture_pa=UINT64_MAX;break;
        case 22:in.revision=1;break;
        }
        assert(scan_verify(&s,saved)<0);
        int rc=scan_prepare(&s,&in);
        assert(!reads);
        if((fault>=1 && fault<=7) || fault>=16) {
            assert(rc<0 && !held && !s.self);continue;
        }
        assert(!rc && held==6 && s.regnum[0]==1 && s.regnum[1]==2 && s.regnum[2]==3);
        struct scan_plan copy=s;
        assert(scan_drop(&copy)<0 && scan_verify(&copy,saved)<0 && scan_prepare(&s,&in)<0);
        assert((scan_verify(&s,saved)==0)==(fault==0));
        assert(!fault?(reads==2250 && s.physical.size==9216000):!s.physical.size);
        assert(scan_verify(&s,saved)<0 && !scan_drop(&s) && !held && scan_drop(&s)<0);
    }
    puts("PASS 23 scanout cases, reg 1/2/3, 2250 pages, separate CPU/DMA, six reverse holds");
}
#endif
