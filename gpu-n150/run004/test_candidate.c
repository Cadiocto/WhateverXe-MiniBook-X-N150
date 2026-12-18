#include "candidate.h"
#include <stdio.h>
#include <stdlib.h>

static unsigned long tests;

#define CHECK(x) do { \
    if (!(x)) { fprintf(stderr, "line %d failed: %s\n", __LINE__, #x); exit(1); } \
    tests++; \
} while (0)

/* Synthetic resources. The observed lengths and flag pattern are the contract. */
static const struct identity target = {
    0x8086,0x46d4,0x1e50,0x8039,0,0x30000,0,0,2,0,
    {PA,0x300000000ULL,16*MIB}, {PA,0x400000000ULL,256*MIB},
    {IO_PORT,0x2000,64},true,true,false,true
};

static const struct memory map = {
    true,true,true,true, 0x10123456, 1, 0x0200,
    {PA,0x110100000ULL,64*MIB}, {PA,0x70000000,68*MIB},
    {PA,0x80000000,SCAN_BYTES}, 1, {{PA,0x100000,4*MIB}}
};

static const struct binding dma = {
    {PA,0x200000000ULL,8192}, {CPU_VA,0xffff888000101000ULL,8192},
    {IOVA,0x60000000,8192}, {GPU_VA,0x10000000000ULL,8192},
    2,2,42,42,true,true,false,false,true
};

static void platform(void)
{
    struct identity p;
    CHECK(classify(NULL) == BAD_ID);
    CHECK(classify(&target) == MATCH_OFFLINE);
#define ID(field, val, rc) do { p=target; p.field=(val); CHECK(classify(&p)==(rc)); } while (0)
    ID(vendor,0x1002,BAD_ID);
    ID(device,0x46d3,BAD_ID);
    ID(device,0x146d4,BAD_ID);
    ID(subvendor,0,BAD_ID);
    ID(subdevice,0x8038,BAD_ID);
    ID(class_code,0x30200,BAD_ID);
    for (unsigned r=1;r<256;r++) {
        ID(revision,r,BAD_STEP);
    }
    ID(slot,0,BAD_BDF);
    ID(segment,1,BAD_BDF);
    ID(bus,1,BAD_BDF);
    ID(function,1,BAD_BDF);
    ID(aperture.start,0,BAD_BAR);
    ID(aperture.bytes,128*MIB,BAD_BAR);
    ID(mmio.start,target.aperture.start,BAD_BAR);
    ID(mmio.start,UINT64_MAX-1,BAD_BAR);
    ID(mmio.start,PA_TOP+1,BAD_BAR);
    ID(mmio.bytes,0,BAD_BAR);
    ID(io.start,65536,BAD_BAR);
    ID(io.kind,PA,BAD_BAR);
    ID(mem64_0,false,BAD_BAR);
    ID(prefetch_2,false,BAD_BAR);
    ID(prefetch_0,true,BAD_BAR);
    ID(mem64_2,false,BAD_BAR);
    printf("classification checks=%lu\n",tests);
}

static void memory(void)
{
    unsigned long before = tests;
    struct span out;
    struct memory m;
    CHECK(stolen(NULL,&map,&out)==BAD_ID);
    CHECK(stolen(&target,NULL,&out)==NO_PROOF);
    CHECK(stolen(&target,&map,NULL)==NO_PROOF);
    CHECK(stolen(&target,&map,&out)==MATCH_OFFLINE);
    CHECK(out.start==0x110100000ULL && out.bytes==64*MIB && out.kind==PA);
    for (unsigned k=1; k<=254; k++) {
        m=map;
        m.ggc=k*256+0x3f;
        m.ownership.bytes=(k<=239 ? 32*k : 4*(k-239))*MIB;
        CHECK(stolen(&target,&m,&out)==MATCH_OFFLINE);
        CHECK(out.bytes==m.ownership.bytes && out.start==m.ownership.start);
    }
    m=map;
    m.low=0xfe000001;
    m.high=0;
    m.ownership.start=0xfe000000;
    CHECK(stolen(&target,&m,&out)==MATCH_OFFLINE);
    CHECK(out.start+out.bytes==UINT64_C(0x102000000));
    m=map;
    m.high=127;
    m.low=0xfc000001;
    m.ownership.start=PA_TOP+1-64*MIB;
    CHECK(stolen(&target,&m,&out)==MATCH_OFFLINE);
    m.low=0xfd000001;
    CHECK(stolen(&target,&m,&out)==BAD_ADDRESS);
#define MEM(field, val, rc) do { m=map; m.field=(val); \
    CHECK(stolen(&target,&m,&out)==(rc)); CHECK(out.kind==UNKNOWN && !out.start && !out.bytes); } while (0)
    MEM(stable_config,false,NO_PROOF);
    MEM(complete_map,false,NO_PROOF);
    MEM(fb_pinned,false,NO_PROOF);
    MEM(translation_known,false,NO_PROOF);
    MEM(count,9,NO_PROOF);
    MEM(ggc,0,BAD_GMS);
    MEM(ggc,0xff00,BAD_GMS);
    MEM(ggc,0x10000,BAD_ADDRESS);
    MEM(high,UINT32_MAX,BAD_ADDRESS);
    MEM(low,UINT32_MAX,BAD_ADDRESS);
    MEM(high,128,BAD_ADDRESS);
    MEM(ownership.bytes,0,BAD_RESERVE);
    MEM(ownership.start,0x10100000,BAD_RESERVE);
    MEM(ownership.kind,IOVA,BAD_RESERVE);
    MEM(rmrr.start,map.ownership.start,RMRR_CONFLICT);
    MEM(rmrr.bytes,PAGE_BYTES,BAD_RESERVE);
    MEM(rmrr.start,target.mmio.start,BAR_CONFLICT);
    MEM(scanout.start,target.aperture.start,BAR_CONFLICT);
    MEM(scanout.start,map.ownership.start-SCAN_BYTES+1,FB_CONFLICT);
    MEM(scanout.start,map.ownership.start+64*MIB-1,FB_CONFLICT);
    MEM(scanout.bytes,SCAN_BYTES-1,BAD_RESERVE);
    MEM(scanout.start,UINT64_MAX-1024,BAD_RESERVE);
    MEM(excluded[0].start,map.ownership.start+4096,RESERVED_CONFLICT);
    MEM(excluded[0].kind,CPU_VA,BAD_RESERVE);
    MEM(excluded[0].bytes,0,BAD_RESERVE);
    m=map;
    m.scanout.start=m.ownership.start-SCAN_BYTES;
    CHECK(stolen(&target,&m,&out)==MATCH_OFFLINE);
    for (unsigned i=0;i<2;i++) {
        m=map;
        m.ownership.start=i ? target.mmio.start : target.aperture.start;
        m.low=(uint32_t)m.ownership.start;
        m.high=(uint32_t)(m.ownership.start>>32);
        CHECK(stolen(&target,&m,&out)==BAR_CONFLICT);
    }
    printf("stolen checks=%lu GMS=256\n",tests-before);
}

static void mapping(void)
{
    unsigned long before = tests;
    struct binding b;
    CHECK(check_binding(NULL)==NO_PROOF);
    CHECK(check_binding(&dma)==MATCH_OFFLINE);
#define DMA(field, val, rc) do { b=dma; b.field=(val); CHECK(check_binding(&b)==(rc)); } while(0)
    DMA(pinned,false,NO_PROOF);
    DMA(in_flight,true,NO_PROOF);
    DMA(coherent_or_synced,false,NO_PROOF);
    DMA(domain,3,BAD_DOMAIN);
    DMA(generation,43,BAD_DOMAIN);
    DMA(page.kind,GPU_VA,BAD_ADDRESS);
    DMA(page.start,PA_TOP+1-8192,BAD_ADDRESS);
    DMA(page.start,PA_TOP+1-12288,MATCH_OFFLINE);
    DMA(cookie.kind,PA,BAD_COOKIE);
    DMA(cookie.start,0,BAD_COOKIE);
    DMA(cookie.start,DMA_TOP+1-4096,BAD_COOKIE);
    DMA(cookie.start,DMA_TOP+1-8192,MATCH_OFFLINE);
    DMA(cookie.start,UINT64_MAX,BAD_COOKIE);
    DMA(cookie.bytes,4096,BAD_COOKIE);
    DMA(cookie_valid,false,BAD_COOKIE);
    DMA(bounced,true,BAD_COOKIE);
    DMA(gpu.kind,IOVA,BAD_VA);
    DMA(gpu.start,GPU_TOP+1,BAD_VA);
    DMA(gpu.start,GPU_TOP+1-8192,MATCH_OFFLINE);
    DMA(cpu.start,UINT64_MAX-4095,BAD_VA);
    DMA(cpu.start,0x800000000000ULL,BAD_VA);
    printf("binding checks=%lu\n",tests-before);
}

static void rotation(void)
{
    uint64_t at;
    for (uint32_t y=0;y<1200;y++)
        for (uint32_t x=0;x<1920;x++) {
            CHECK(rotate(x,y,1,4800,&at));
            CHECK(at<SCAN_BYTES && at%4==0 && at/4800==x && 1199-(at%4800)/4==y);
        }
    CHECK(!rotate(1920,0,1,4800,&at));
    CHECK(!rotate(0,1200,1,4800,&at));
    CHECK(!rotate(0,0,2,4800,&at));
    CHECK(!rotate(0,0,1,7680,&at));
    CHECK(!rotate(0,0,1,4800,NULL));
    puts("rotation inverse checked on 2304000 coordinates");
}

int main(void)
{
    platform();
    memory();
    mapping();
    rotation();
    printf("PASS assertions=%lu, hardware=NOT_TESTED\n",tests);
    return 0;
}
